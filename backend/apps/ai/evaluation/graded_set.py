"""The ADR-079 §9 graded question set (IR-1430): schema, minimums, split, lock. Pure.

One set serves search and answer scoring alike. Every question carries its kind,
its expected outcome, its passages (Record, page, quote) each graded 0/1/2, and a
reference answer. 60% is development, 40% held out, each part pinned by SHA-256.
"""

from __future__ import annotations

import hashlib
import json
import math
import re
import unicodedata
from collections import Counter, defaultdict
from typing import Any, Iterable, Mapping, Sequence

from .labels import QuestionSetError, _validate_quote, normalize

SCHEMA_VERSION = 1

#: proxy_starter's ten kinds, then the five ADR-079 §9 adds.
KINDS = {
    "mechanism": "a paraphrased question about how or why something works",
    "exact-term": "a specific term, name or number the passage states",
    "near-duplicate": "telling one paper from a close sibling",
    "cross-paper": "an answer drawn from two or more papers",
    "formula": "answered by a transcribed display formula",
    "follow-up-after-grounded": "a follow-up to a question the corpus answered",
    "general-knowledge": "answered without the corpus",
    "off-corpus-research": "research the corpus does not hold; must be refused",
    "ambiguous": "too vague to answer without asking what is meant",
    "follow-up-after-direct": "a follow-up to a question answered without the corpus",
    "table-number": "a value read from a table",
    "figure": "answered by a figure's caption",
    "multi-passage": "needs two or more passages to answer",
    "misspelled": "misspelled words in the question",
    "taglish": "asked in Taglish or Filipino",
}
NEW_KINDS = ("table-number", "figure", "multi-passage", "misspelled", "taglish")
#: Kinds whose questions carry no passage, and the outcome each expects.
NO_PASSAGE_KINDS = {
    "general-knowledge": "answer",
    "off-corpus-research": "refuse",
    "ambiguous": "clarify",
    "follow-up-after-direct": "answer",
}
FOLLOW_UP_KINDS = ("follow-up-after-grounded", "follow-up-after-direct")
OUTCOMES = ("answer", "refuse", "clarify")
GRADES = (0, 1, 2)
SPLITS = ("development", "held_out")
LABEL_STATUSES = ("ai_drafted", "ai_checked")
AI_CHECKED_NOTE = "AI-checked, not human-checked"
MIN_LABELLED = 200
MIN_PER_KIND = 20
HELD_OUT_SHARE = 0.4
MIN_UNSHARED_SHARE = 1 / 3
#: A question from these sets was seen while tuning, so it never goes in held out.
TUNED_SOURCES = ("proxy_starter", "answer-quality-v2")
QUESTION_FIELDS = ("id", "kind", "split", "question", "expected_outcome", "passages",
                   "reference_answer", "source")


class GradedSetError(QuestionSetError):
    """The graded set cannot be locked as it stands."""


# -- content words ----------------------------------------------------------------

STOPWORDS = frozenset("""
a about above after again against all also am an and any are as at be because been before
being below between both but by can could did do does doing down during each few for from
further had has have having he her here hers him his how i if in into is it its itself just
me more most my no nor not now of off on once only or other our out over own same she should
so some such than that the their theirs them then there these they this those through to too
under until up very was we were what when where which while who whom why will with would you
your yours give tell explain describe show say said says one two many much use used using
ano yung ang ng sa mga na ba po lang naman kung ito iyan iyon yan nila niya nito para ay
saan bakit paano sino ilan anong ung nung yun dun din rin daw raw pa pala kasi tapos kay
ni si mo ko ka siya sila natin namin ninyo nyo talaga meron wala may
""".split())

_TOKEN = re.compile(r"[0-9a-z]+")


def _stem(word: str) -> str:
    """Fold simple endings so "clusters" and "cluster" count as one word."""
    if len(word) > 5:
        return word[:5]
    if len(word) >= 4 and word.endswith("s"):
        return word[:-1]
    return word


def content_words(text: str) -> set[str]:
    folded = unicodedata.normalize("NFKC", str(text or "")).casefold()
    return {_stem(w) for w in _TOKEN.findall(folded) if len(w) >= 3 and w not in STOPWORDS}


def shares_content_word(question: Mapping) -> bool:
    """Whether the question shares a content word with a passage's quote or its paper's title."""
    asked = content_words(question.get("question", ""))
    for passage in question.get("passages") or ():
        if asked & (content_words(passage.get("quote", "")) | content_words(passage.get("record", ""))):
            return True
    return False


# -- validation -------------------------------------------------------------------


def _check_passage(qid: str, n: int, passage: Any, titles: set[str], errors: list[str]) -> None:
    where = f"{qid}: passage {n}"
    if not isinstance(passage, Mapping):
        errors.append(f"{where} must be an object")
        return
    if passage.get("record") not in titles:
        errors.append(f"{where}: record {str(passage.get('record'))[:60]!r} is not a corpus title")
    page = passage.get("page")
    if not isinstance(page, int) or isinstance(page, bool) or page < 1:
        errors.append(f"{where}: page must be a whole number from 1")
    try:
        _validate_quote(str(passage.get("quote") or ""), where)
    except QuestionSetError as exc:
        errors.append(str(exc))
    if passage.get("grade") not in GRADES or isinstance(passage.get("grade"), bool):
        errors.append(f"{where}: grade must be 0, 1 or 2")


def _check_question(q: Mapping, titles: set[str], errors: list[str]) -> None:
    qid = str(q.get("id"))
    for field in QUESTION_FIELDS:
        value = q.get(field)
        if value in (None, "") or (field != "passages" and value == []):
            errors.append(f"{qid}: missing {field}")
    kind = q.get("kind")
    if kind not in KINDS:
        errors.append(f"{qid}: unknown kind {kind!r}")
        return
    if q.get("split") not in SPLITS:
        errors.append(f"{qid}: split must be one of {', '.join(SPLITS)}")
    outcome = q.get("expected_outcome")
    if outcome not in OUTCOMES:
        errors.append(f"{qid}: expected_outcome {outcome!r} is not one of {', '.join(OUTCOMES)}")
    passages = q.get("passages")
    if not isinstance(passages, list):
        errors.append(f"{qid}: passages must be a list")
        return
    for n, passage in enumerate(passages, 1):
        _check_passage(qid, n, passage, titles, errors)
    quotes = [(p.get("record"), normalize(str(p.get("quote", ""))))
              for p in passages if isinstance(p, Mapping)]
    if len(quotes) != len(set(quotes)):
        errors.append(f"{qid}: the same passage is listed twice")

    if kind in NO_PASSAGE_KINDS:
        if passages:
            errors.append(f"{qid}: a {kind} question carries no passages")
        if outcome != NO_PASSAGE_KINDS[kind]:
            errors.append(f"{qid}: a {kind} question expects {NO_PASSAGE_KINDS[kind]}")
    else:
        if outcome != "answer":
            errors.append(f"{qid}: a {kind} question expects answer")
        direct = [p for p in passages if isinstance(p, Mapping) and p.get("grade") == 2]
        if not direct:
            errors.append(f"{qid}: needs at least one passage of grade 2")
        if kind == "multi-passage" and len(direct) < 2:
            errors.append(f"{qid}: a multi-passage question needs two passages of grade 2")
        if kind == "cross-paper" and len({p.get("record") for p in direct}) < 2:
            errors.append(f"{qid}: a cross-paper question needs grade 2 passages from two papers")

    if kind in FOLLOW_UP_KINDS:
        history = q.get("history")
        if not (isinstance(history, list) and history
                and all(isinstance(t, str) and t.strip() for t in history)):
            errors.append(f"{qid}: a follow-up needs its earlier turns in history")
        resolved = q.get("resolved_question")
        if not (isinstance(resolved, str) and resolved.strip()):
            errors.append(f"{qid}: a follow-up needs its resolved_question")
    elif q.get("history"):
        errors.append(f"{qid}: only follow-up kinds carry history")

    source = str(q.get("source") or "")
    if source.split(":")[0] in TUNED_SOURCES and q.get("split") != "development":
        errors.append(f"{qid}: {source} was used for tuning, so it stays in development")


def _leak_keys(q: Mapping) -> set[tuple]:
    """The paper and question pairs a question stands for."""
    asked = normalize(str(q.get("question", "")))
    passages = [p for p in q.get("passages") or () if isinstance(p, Mapping)]
    keys = {("question", str(p.get("record")), asked) for p in passages} or {("question", "", asked)}
    keys |= {("passage", str(p.get("record")), normalize(str(p.get("quote", ""))))
             for p in passages if p.get("grade") in (1, 2)}
    return keys


def leaks(questions: Iterable[Mapping]) -> list[dict]:
    """Paper and question pairs present in both parts."""
    seen: dict[tuple, dict[str, list]] = defaultdict(lambda: {s: [] for s in SPLITS})
    for q in questions:
        if q.get("split") in SPLITS:
            for key in _leak_keys(q):
                seen[key][q["split"]].append(q.get("id"))
    return [{"kind": key[0], "record": key[1], "text": key[2][:80], **ids}
            for key, ids in sorted(seen.items()) if all(ids[s] for s in SPLITS)]


def _held_out_bounds(n: int) -> tuple[int, int]:
    return math.floor(n * HELD_OUT_SHARE), math.ceil(n * HELD_OUT_SHARE)


def validate_set(data: Mapping, *, min_labelled: int = MIN_LABELLED,
                 min_per_kind: int = MIN_PER_KIND, kinds: Sequence[str] = tuple(KINDS)) -> dict:
    """Why ``data`` is not a usable graded set, plus its counts. ``ok`` when there is no error."""
    errors: list[str] = []
    if data.get("schema_version") != SCHEMA_VERSION:
        errors.append(f"schema_version must be {SCHEMA_VERSION}")
    for field in ("set_id", "version", "written_by"):
        if not data.get(field):
            errors.append(f"{field} is required")
    if data.get("tier") != "proxy":
        errors.append("tier must be proxy: the set holds proxy-corpus papers only (ADR-023)")
    status = data.get("label_status")
    if status not in LABEL_STATUSES:
        errors.append(f"label_status must be one of {', '.join(LABEL_STATUSES)}")
    if status == "ai_checked" and data.get("label_note") != AI_CHECKED_NOTE:
        errors.append(f"an ai_checked set says {AI_CHECKED_NOTE!r} in label_note")
    titles = set((data.get("corpus") or {}).get("titles") or ())
    if not titles:
        errors.append("corpus.titles is required")

    questions = [q for q in data.get("questions") or () if isinstance(q, Mapping)]
    ids = Counter(str(q.get("id")) for q in questions)
    errors += [f"duplicate id {qid}" for qid, n in ids.items() if n > 1]
    for q in questions:
        _check_question(q, titles, errors)

    counts = {k: {s: 0 for s in SPLITS} for k in kinds}
    unshared: dict[str, dict[str, int]] = {}
    tuned: Counter = Counter()
    for q in questions:
        kind = q.get("kind")
        if kind in counts and q.get("split") in SPLITS:
            counts[kind][q["split"]] += 1
        if kind in KINDS and kind not in NO_PASSAGE_KINDS:
            row = unshared.setdefault(kind, {"unshared": 0, "of": 0})
            row["of"] += 1
            row["unshared"] += not shares_content_word(q)
        if str(q.get("source") or "").split(":")[0] in TUNED_SOURCES:
            tuned[kind] += 1

    for kind in kinds:
        n = sum(counts[kind].values())
        if n < min_per_kind:
            errors.append(f"{kind}: fewer than {min_per_kind} questions ({n})")
        low, high = _held_out_bounds(n)
        if n and not low <= counts[kind]["held_out"] <= high:
            errors.append(f"{kind}: {counts[kind]['held_out']} of {n} held out; "
                          f"40% is {low}" + (f" or {high}" if high != low else ""))
    for kind, row in unshared.items():
        if row["unshared"] < row["of"] * MIN_UNSHARED_SHARE:
            errors.append(f"{kind}: only {row['unshared']} of {row['of']} share no content "
                          "word with their passages; at least a third must")
    labelled = sum(1 for q in questions if q.get("passages"))
    if labelled < min_labelled:
        errors.append(f"labelled questions: fewer than {min_labelled} ({labelled})")

    found = leaks(questions)
    errors += [f"leak: {row['kind']} {row['text']!r} in development {row['development']} "
               f"and held out {row['held_out']}" for row in found]
    grades = Counter(p.get("grade") for q in questions for p in q.get("passages") or ()
                     if isinstance(p, Mapping))
    return {
        "set_id": data.get("set_id"), "version": data.get("version"),
        "label_status": status, "questions": len(questions), "labelled": labelled,
        "counts": counts, "unshared": unshared, "tuned": dict(tuned),
        "grades": {g: grades.get(g, 0) for g in GRADES},
        "leaks": found, "digests": split_digests(data), "errors": errors, "ok": not errors,
    }


# -- split ------------------------------------------------------------------------


def _order(ids: Iterable[str]) -> str:
    return hashlib.sha256("|".join(sorted(ids)).encode("utf-8")).hexdigest()


def assign_splits(questions: Sequence[dict], *, held_out_share: float = HELD_OUT_SHARE
                  ) -> list[dict]:
    """Give every question a split, deterministically, with no pair in both parts.

    Questions that share a paper and question pair move together. A group holding a
    tuned question goes to development. The rest fill each kind's held-out quota in
    the order of a digest of their ids, so nobody picks which questions are held out.
    """
    parent = list(range(len(questions)))

    def root(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    owner: dict[tuple, int] = {}
    for i, q in enumerate(questions):
        for key in _leak_keys(q):
            if key in owner:
                parent[root(i)] = root(owner[key])
            else:
                owner[key] = i
    groups: dict[int, list[int]] = defaultdict(list)
    for i in range(len(questions)):
        groups[root(i)].append(i)

    totals = Counter(q["kind"] for q in questions)
    quota = {k: round(n * held_out_share) for k, n in totals.items()}
    held: Counter = Counter()
    split = {}
    ordered = sorted(groups.values(), key=lambda g: _order(questions[i]["id"] for i in g))
    for members in ordered:
        kinds = Counter(questions[i]["kind"] for i in members)
        tuned = any(str(questions[i].get("source") or "").split(":")[0] in TUNED_SOURCES
                    for i in members)
        fits = all(held[k] + n <= quota[k] for k, n in kinds.items())
        part = "held_out" if fits and not tuned else "development"
        if part == "held_out":
            held.update(kinds)
        for i in members:
            split[i] = part
    return [{**q, "split": split[i]} for i, q in enumerate(questions)]


# -- lock -------------------------------------------------------------------------


def _digest(value: Any) -> str:
    blob = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()


def split_digests(data: Mapping) -> dict[str, str]:
    """SHA-256 of each part's questions, independent of their order in the file."""
    out = {}
    for split in SPLITS:
        rows = sorted((q for q in data.get("questions") or () if isinstance(q, Mapping)
                       and q.get("split") == split), key=lambda q: str(q.get("id")))
        out[split] = _digest(rows)
    return out


def set_digest(data: Mapping) -> str:
    """The questions and the corpus: what a label check covered."""
    return _digest({"corpus": data.get("corpus"), "questions": data.get("questions")})


LOCK_KEYS = ("set_id", "version", "development", "held_out", "corpus", "label_check_sha256")


def make_lock(data: Mapping, *, label_check: Mapping) -> dict:
    if data.get("label_status") != "ai_checked":
        raise GradedSetError("only an ai_checked set is locked: apply the label check first")
    digests = split_digests(data)
    counts = Counter(q.get("split") for q in data.get("questions") or ())
    lock = {"set_id": data.get("set_id"), "version": data.get("version"),
            "development": digests["development"], "held_out": digests["held_out"],
            "corpus": _digest(data.get("corpus")),
            "questions": {s: counts.get(s, 0) for s in SPLITS},
            "label_check_sha256": _digest(label_check),
            "checkers": list(label_check.get("checkers") or ()),
            "answer_model": label_check.get("answer_model"),
            "note": AI_CHECKED_NOTE}
    lock["lock_sha256"] = _digest(lock)
    return lock


def check_lock(data: Mapping, lock: Mapping) -> list[str]:
    """The lock entries the set no longer matches; empty when it matches."""
    digests = split_digests(data)
    current = {"set_id": data.get("set_id"), "version": data.get("version"),
               "development": digests["development"], "held_out": digests["held_out"],
               "corpus": _digest(data.get("corpus"))}
    problems = [key for key in LOCK_KEYS if key in current and current[key] != lock.get(key)]
    body = {k: v for k, v in lock.items() if k != "lock_sha256"}
    if lock.get("lock_sha256") != _digest(body):
        problems.append("lock_sha256")
    return problems
