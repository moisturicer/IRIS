"""Why a stored answer cites the wrong page (IR-1120). Reads files only: no database, no vendor.

    python apps/ai/evaluation/page_misses.py --run <run.json> --set <set.json> \
        --chunks <chunks.json> [--shown <shown.json>] [--pdfs <dir>] [--verdicts <v.json>]

``--chunks`` lists active passages as {id, record_id, page, content, bboxes}; ``--shown``
lists {run, chunk} for each passage the model was given; ``--pdfs`` holds <record_id>.pdf.
The SQL for the first two is in docs/evaluation/page-misses/README.md.
"""
from __future__ import annotations

import argparse
import json
import re
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

#: A quote is matched as overlapping windows, so a line break or hyphen does not hide it.
_WINDOW, _STEP, _ON_PAGE = 24, 6, 0.5


def squash(text) -> str:
    return re.sub(r"[^a-z0-9]", "", unicodedata.normalize("NFKC", text or "").lower())


def word_pages(quote: str, texts) -> set[int]:
    """1-based pages holding most of ``quote``. ``texts`` gives each page one or more readings."""
    wanted = squash(quote)
    windows = [wanted[i:i + _WINDOW] for i in range(0, max(1, len(wanted) - _WINDOW + 1), _STEP)]
    found = set()
    for number, readings in enumerate(texts, 1):
        have = [squash(r) for r in readings]
        if wanted and sum(any(w in r for r in have) for w in windows) / len(windows) >= _ON_PAGE:
            found.add(number)
    return found


def expected_pages(labels: dict, part: str = "development"):
    """(case id, family, paper title, page, extra accepted pages, quotes), one per expected page."""
    for q in labels.get("questions", []):
        if q.get("split") != part:
            continue
        pages = defaultdict(list)
        for p in q.get("passages") or []:
            if p.get("grade") == 2:
                pages[p["record"], p["page"]].append(p["quote"])
        for (title, page), quotes in pages.items():
            yield q["id"], q["kind"], title, page, (), quotes
    for case in labels.get("cases", []):
        for p in case["expect"].get("pages", []):
            yield case["id"], case["family"], p["record"], p["page"], tuple(p.get("also", ())), []


def passage_pages(chunk: dict) -> set[int]:
    pages = {box["page"] for box in chunk.get("bboxes") or [] if "page" in box}
    return pages | ({chunk["page"]} if chunk.get("page") else set())


def match_passage(citation: dict, chunks) -> dict | None:
    """The stored passage a citation quotes."""
    text = squash(citation.get("text") or citation.get("quote"))
    if not text:
        return None
    hits = [c for c in chunks if text in squash(c["content"])]
    hits.sort(key=lambda c: c.get("page") != citation.get("page"))
    return hits[0] if hits else None


def classify(labels, run, chunks, *, shown=None, page_texts=None, part="development") -> list[dict]:
    """One entry per expected page, with the mechanical reason it was or was not cited."""
    ids = run["access"]["title_to_id"]
    scores = {s["id"]: s for s in run["scores"]["agent"]}
    by_record = defaultdict(list)
    for chunk in chunks:
        by_record[chunk["record_id"]].append(chunk)
    given = defaultdict(set)
    for row in shown or []:
        given[row["run"]].add(row["chunk"])
    out = []
    for case_id, family, title, page, also, quotes in expected_pages(labels, part):
        record, score = ids[title], scores[case_id]
        turns = run["rows"]["agent"][case_id]["turns"]
        turn = turns[-1] if turns else {}
        citations = (turn.get("public_answer") or {}).get("citations") or []
        accepted = {page, *also}
        same = [c for c in citations if c.get("record_id") == record]
        entry = {"id": case_id, "family": family, "record_id": record, "page": page,
                 "correct": score["correctness"], "hit": any(c["page"] in accepted for c in same)}
        words = set()
        if page_texts and record in page_texts:
            for quote in quotes:
                words |= word_pages(quote, page_texts[record])
        entry["word_pages"] = sorted(words)
        gold = [c for c in by_record[record]
                if any(squash(q) in squash(c["content"]) for q in quotes)]
        if not score["failed"] and words:
            entry["opens_words"] = any(c["page"] in words for c in same)
        if score["failed"]:
            entry.update(cause="failed", hit=False)
        elif entry["hit"]:
            entry["cause"] = "hit"
        elif not citations:
            entry["cause"] = "no_citation"
        elif not same:
            entry["cause"] = "other_paper"
        else:
            cited = [match_passage(c, by_record[record]) for c in same]
            spans = any(c and accepted & passage_pages(c) for c in cited)
            entry["cause"] = "cited_passage_spans_page" if spans else "other_passage"
        if shown is not None and gold:
            entry["shown"] = any(c["id"] in given[turn.get("runtime_run_id")] for c in gold)
        out.append(entry)
    return out


def summarize(entries, verdicts=None) -> dict:
    """Counts by cause, then by family; ``verdicts`` adds a reader's judgement per miss."""
    answered = [e for e in entries if e["cause"] != "failed"]
    misses = [e for e in answered if not e["hit"]]
    judged = [e for e in answered if "opens_words" in e]
    result = {
        "expected_pages": len(entries), "failed": len(entries) - len(answered),
        "cited": len(answered) - len(misses), "missed": len(misses),
        "causes": dict(Counter(e["cause"] for e in misses)),
        "by_family": {f: dict(Counter(e["cause"] for e in misses if e["family"] == f))
                      for f in sorted({e["family"] for e in misses})},
        "words_checked": len(judged),
        "cited_by_label": sum(e["hit"] for e in judged),
        "opens_words": sum(e["opens_words"] for e in judged),
        "label_hits_without_words": sum(e["hit"] and not e["opens_words"] for e in judged),
    }
    if verdicts:
        keys = [f"{e['id']}:{e['record_id']}" for e in misses]
        absent = sorted(set(keys) - set(verdicts))
        if absent:
            raise ValueError(f"misses without a verdict: {', '.join(absent)}")
        result["verdicts"] = dict(Counter(verdicts[k]["cause"] for k in keys))
        result["verdicts_by_family"] = {
            f: dict(Counter(verdicts[f"{e['id']}:{e['record_id']}"]["cause"]
                            for e in misses if e["family"] == f))
            for f in result["by_family"]}
    return result


def _read_pdfs(directory: Path) -> dict:
    import pdfplumber

    out = {}
    for path in sorted(directory.glob("*.pdf")):
        with pdfplumber.open(path) as pdf:
            pages = []
            for page in pdf.pages:
                left, top, right, bottom = page.bbox
                middle = (left + right) / 2
                # Whole page plus each half, so two-column text is not interleaved.
                pages.append([page.extract_text(x_tolerance=1.5) or ""] + [
                    page.crop(box).extract_text(x_tolerance=1.5) or ""
                    for box in ((left, top, middle, bottom), (middle, top, right, bottom))])
        out[int(path.stem)] = pages
    return out


def main(argv=None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--run", required=True, type=Path)
    parser.add_argument("--set", required=True, type=Path, dest="labels")
    parser.add_argument("--chunks", required=True, type=Path)
    parser.add_argument("--shown", type=Path)
    parser.add_argument("--pdfs", type=Path)
    parser.add_argument("--verdicts", type=Path)
    parser.add_argument("--part", default="development", choices=["development"])
    args = parser.parse_args(argv)

    def load(path):
        return json.loads(path.read_text(encoding="utf-8")) if path else None

    entries = classify(load(args.labels), load(args.run), load(args.chunks),
                       shown=load(args.shown), part=args.part,
                       page_texts=_read_pdfs(args.pdfs) if args.pdfs else None)
    verdicts = load(args.verdicts)
    print(json.dumps(summarize(entries, verdicts and verdicts["misses"]), indent=2))


if __name__ == "__main__":
    main()
