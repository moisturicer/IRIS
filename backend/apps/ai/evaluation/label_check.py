"""Two models of different families check every graded label (ADR-079 §6, IR-1430). Pure.

A label is kept only when both checkers give its grade; the rest are disagreements.
"""

from __future__ import annotations

import copy
import hashlib
import json
import re
from dataclasses import dataclass
from typing import Callable, Iterable, Mapping, Optional, Sequence

from . import graded_set as gs

PROMPT_VERSION = 1
KEY_ENV = "EVAL_LABEL_CHECK_API_KEY"
BASE_URL_ENV = "EVAL_LABEL_CHECK_BASE_URL"
DEFAULT_BASE_URL = "https://openrouter.ai/api/v1"
DEFAULT_MAX_OUTPUT_TOKENS = 400

SYSTEM = """You check relevance labels for a search evaluation.
You are given a question, any earlier turns of the conversation, and numbered passages from
research papers. Grade every passage for the question:
2 = directly answers the question, or states a fact the answer needs;
1 = partly helps: related context or part of an answer, not enough on its own;
0 = not relevant to the question.
Judge only from the passage text. Reply with JSON only, no other text:
{"grades": [{"passage": 1, "grade": 2}, {"passage": 2, "grade": 0}]}
with exactly one entry for every passage."""


class LabelCheckError(ValueError):
    """A label check cannot run, or a checker's reply is not a grading."""


def family(model: str) -> str:
    """The vendor family a model id names: ``openai/gpt-x`` is ``openai``."""
    name = str(model).strip().casefold()
    return name.split("/", 1)[0] if "/" in name else name.split("-", 1)[0]


def family_problems(checkers: Sequence[str], answer_model: str) -> list[str]:
    problems = []
    if len(checkers) != 2:
        problems.append(f"name exactly two checkers, not {len(checkers)}")
    families = [family(m) for m in checkers]
    if len(set(families)) != len(families):
        problems.append(f"the checkers are the same family ({', '.join(families)})")
    for model in checkers:
        if family(model) == family(answer_model):
            problems.append(f"{model} is the answering model's family ({family(answer_model)})")
    return problems


@dataclass(frozen=True)
class Item:
    question_id: str
    question: str
    history: tuple[str, ...]
    passages: tuple[dict, ...]


def plan(data: Mapping, passage_text: Callable[[str, int, str], Optional[str]]) -> list[Item]:
    """One item per question that carries passages, each passage with its chunk text."""
    items = []
    for q in data.get("questions") or ():
        if not q.get("passages"):
            continue
        passages = []
        for p in q["passages"]:
            text = passage_text(p["record"], p["page"], p["quote"])
            if not text:
                raise LabelCheckError(f"{q['id']}: no chunk holds the quote "
                                      f"{p['quote'][:50]!r}; validate the set first")
            passages.append({"paper": p["record"], "page": p["page"], "text": text})
        items.append(Item(str(q["id"]), q.get("resolved_question") or q["question"],
                          tuple(q.get("history") or ()), tuple(passages)))
    return items


def request(item: Item) -> str:
    """What a checker is sent: the question and the passages, never a grade."""
    body: dict = {"question": item.question}
    if item.history:
        body["earlier_turns"] = list(item.history)
    body["passages"] = [{"n": n, **p} for n, p in enumerate(item.passages, 1)]
    return json.dumps(body, ensure_ascii=False, indent=1)


def _digest(value) -> str:
    blob = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()


def prompt_digest() -> str:
    return _digest({"version": PROMPT_VERSION, "system": SYSTEM})


def record_digest(record: Mapping) -> str:
    return gs._digest(record)


def carry_over(old_items: Sequence[Item], old_record: Mapping, items: Sequence[Item]) -> dict:
    """Earlier grades for questions whose request is unchanged, keyed by their new ids."""
    earlier = {_digest(request(i)): old_record["results"][i.question_id]
               for i in old_items if i.question_id in old_record.get("results", {})}
    return {i.question_id: copy.deepcopy(earlier[_digest(request(i))])
            for i in items if _digest(request(i)) in earlier}


def pairs(items: Sequence[Item], checkers: Sequence[str], *, done: Optional[Mapping] = None
          ) -> list[tuple[Item, str]]:
    """Every (question, checker) call still to make; ``done`` skips graded ones."""
    results = (done or {}).get("results") or {}
    return [(item, model) for item in items for model in checkers
            if "grades" not in (results.get(item.question_id) or {}).get(model, {})]


def estimate(items: Sequence[Item], *, checkers: Sequence[str], prices: Mapping,
             max_output_tokens: int, set_sha256: str, answer_model: str,
             done: Optional[Mapping] = None) -> dict:
    """Calls and worst-case cost, bounding input tokens by bytes and output by the cap."""
    missing = [m for m in checkers if not isinstance(prices.get(m), Mapping)
               or not {"input", "output"} <= set(prices[m])]
    if missing:
        raise LabelCheckError(f"no input and output price for {', '.join(missing)}")
    todo = pairs(items, checkers, done=done)
    by_checker = {m: {"calls": 0, "worst_case_usd": 0.0} for m in checkers}
    for item, model in todo:
        in_bytes = len((SYSTEM + request(item)).encode("utf-8"))
        price = prices[model]
        row = by_checker[model]
        row["calls"] += 1
        row["worst_case_usd"] += (in_bytes * float(price["input"])
                                  + max_output_tokens * float(price["output"])) / 1e6
    asked = sorted({item.question_id for item, _ in todo})
    identity = {"set_sha256": set_sha256, "checkers": list(checkers), "answer_model": answer_model,
                "prices": {m: dict(prices[m]) for m in checkers},
                "max_output_tokens": max_output_tokens, "prompt_sha256": prompt_digest(),
                "pairs": [[item.question_id, model] for item, model in todo]}
    return {"questions": len(asked),
            "labels": sum(len(i.passages) for i in items if i.question_id in asked),
            "calls": len(todo), "max_output_tokens": max_output_tokens,
            "worst_case_usd": sum(r["worst_case_usd"] for r in by_checker.values()),
            "by_checker": by_checker, "estimate_id": _digest(identity)[:16]}


def parse_grades(reply: str, n: int) -> list[int]:
    body = re.sub(r"^```(?:json)?\s*|\s*```$", "", str(reply or "").strip())
    try:
        parsed = json.loads(body)
    except ValueError:
        raise LabelCheckError("the checker did not reply with JSON") from None
    rows = parsed.get("grades") if isinstance(parsed, dict) else None
    if not isinstance(rows, list) or len(rows) != n:
        raise LabelCheckError(f"the checker graded {len(rows or [])} passages, not {n}")
    grades: dict[int, int] = {}
    for row in rows:
        number = row.get("passage") if isinstance(row, dict) else None
        grade = row.get("grade") if isinstance(row, dict) else None
        if (number not in range(1, n + 1) or number in grades or grade not in gs.GRADES
                or isinstance(grade, bool)):
            raise LabelCheckError("the checker's grades are not one 0, 1 or 2 per passage")
        grades[number] = grade
    return [grades[k] for k in range(1, n + 1)]


def run_check(todo: Iterable[tuple[Item, str]], llms: Mapping, *, max_calls: int) -> dict:
    """Send each call in turn, stopping at ``max_calls``. A failure is recorded, not raised."""
    calls, results = 0, {}
    for item, model in todo:
        if calls >= max_calls:
            break
        calls += 1
        try:
            reply = llms[model].generate(SYSTEM, request(item))
            outcome = {"grades": parse_grades(reply, len(item.passages))}
        except LabelCheckError as exc:
            outcome = {"error": str(exc)}
        except Exception as exc:  # a vendor failure: its message may carry request details
            outcome = {"error": type(exc).__name__}
        results.setdefault(item.question_id, {})[model] = outcome
    return {"calls": calls, "results": results}


def make_record(data: Mapping, items: Sequence[Item], run: Mapping, *, checkers: Sequence[str],
                answer_model: str, estimate_id: str) -> dict:
    by_id = {str(q["id"]): q for q in data.get("questions") or ()}
    labels = [{"question_id": item.question_id, "n": n, "record": p["record"],
               "page": p["page"], "quote": p["quote"], "grade": p["grade"]}
              for item in items for n, p in enumerate(by_id[item.question_id]["passages"], 1)]
    return {"set_id": data.get("set_id"), "version": data.get("version"),
            "set_sha256": gs.set_digest(data), "prompt_version": PROMPT_VERSION,
            "prompt_sha256": prompt_digest(), "checkers": list(checkers),
            "answer_model": answer_model, "estimate_ids": [estimate_id],
            "calls": run["calls"], "labels": labels, "results": copy.deepcopy(run["results"]),
            "note": gs.AI_CHECKED_NOTE}


def merge(record: Mapping, run: Mapping, *, estimate_id: Optional[str] = None) -> dict:
    """A resumed run's grades added to an earlier record."""
    merged = copy.deepcopy(dict(record))
    for qid, by_model in run["results"].items():
        merged["results"].setdefault(qid, {}).update(copy.deepcopy(by_model))
    merged["calls"] = merged.get("calls", 0) + run["calls"]
    if estimate_id:
        merged["estimate_ids"] = [*merged.get("estimate_ids", []), estimate_id]
    return merged


def agreement(record: Mapping) -> dict:
    kept, disagreements, unchecked = 0, [], []
    for label in record["labels"]:
        given = {}
        for model in record["checkers"]:
            outcome = (record["results"].get(label["question_id"]) or {}).get(model) or {}
            grades = outcome.get("grades")
            given[model] = grades[label["n"] - 1] if grades else None
        row = {"question_id": label["question_id"], "n": label["n"], "record": label["record"],
               "quote": label["quote"], "label": label["grade"], "grades": given}
        if any(g is None for g in given.values()):
            unchecked.append(row)
        elif all(g == label["grade"] for g in given.values()):
            kept += 1
        else:
            disagreements.append(row)
    return {"labels": len(record["labels"]), "kept": kept, "disagreements": disagreements,
            "unchecked": unchecked}


def _still_answerable(q: Mapping) -> bool:
    direct = [p for p in q["passages"] if p["grade"] == 2]
    if q["kind"] == "multi-passage":
        return len(direct) >= 2
    if q["kind"] == "cross-paper":
        return len({p["record"] for p in direct}) >= 2
    return bool(direct)


def apply_check(data: Mapping, record: Mapping, *, drop_unchecked: bool = False) -> tuple[dict, dict]:
    """The set with disagreed (and, if asked, unchecked) labels removed, re-split, ai_checked."""
    if record.get("set_sha256") != gs.set_digest(data):
        raise LabelCheckError("the label check is for another version of the set")
    summary = agreement(record)
    if summary["unchecked"] and not drop_unchecked:
        raise LabelCheckError(f"{len(summary['unchecked'])} labels are unchecked; "
                              "resume the check before applying it")
    unchecked = [{"question_id": u["question_id"], "n": u["n"]} for u in summary["unchecked"]]
    drop = ({(d["question_id"], d["n"]) for d in summary["disagreements"]}
            | {(u["question_id"], u["n"]) for u in unchecked})
    kept, removed = [], []
    for q in copy.deepcopy(list(data["questions"])):
        if q.get("passages"):
            q["passages"] = [p for n, p in enumerate(q["passages"], 1)
                             if (str(q["id"]), n) not in drop]
            if q["kind"] not in gs.NO_PASSAGE_KINDS and not _still_answerable(q):
                removed.append(str(q["id"]))
                continue
        q.pop("split", None)
        kept.append(q)
    report = {"labels": summary["labels"], "kept": summary["kept"],
              "disagreements": len(summary["disagreements"]), "unchecked": unchecked,
              "removed_questions": removed}
    checked = {**copy.deepcopy(dict(data)), "questions": gs.assign_splits(kept),
               "label_status": "ai_checked", "label_note": gs.AI_CHECKED_NOTE,
               "label_check": {"checkers": list(record["checkers"]),
                               "answer_model": record["answer_model"],
                               "draft_sha256": record["set_sha256"],
                               "record_sha256": record_digest(record), **report}}
    return checked, report
