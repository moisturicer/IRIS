"""IR-1431: pooling grades the passages no label covers and reports the distractor share. Pure."""

import copy
import json

import pytest

from apps.ai.evaluation import graded_set as gs
from apps.ai.evaluation import label_check as lc
from apps.ai.evaluation import pooling as pl

PAPER = "A Paper About Galaxy Clusters"
OTHER = "A Paper About Tidal Streams"
CHECKERS = ("openai/checker-a", "google/checker-b")
ANSWER = "anthropic/answerer"
PRICES = {"openai/checker-a": {"input": 1.0, "output": 4.0},
          "google/checker-b": {"input": 2.0, "output": 8.0}}


def _chunk(cid, text=None, title=PAPER, page=1, neighbours=()):
    text = text or f"Chunk {cid} says something distinct about topic number {cid} in full."
    return pl.Chunk(cid, 1 if title == PAPER else 2, title, page, text, tuple(neighbours))


CHUNKS = {c.chunk_id: c for c in (_chunk(n) for n in range(1, 31))}


def resolve(ids):
    return {i: CHUNKS[i] for i in ids if i in CHUNKS}


def _q(qid, split="development", kind="mechanism", labelled=(1,), **extra):
    """A question whose labels are the quotes of the chunks in ``labelled`` (grade 2)."""
    passages = [{"record": CHUNKS[c].record_title, "page": 1, "grade": 2,
                 "quote": " ".join(CHUNKS[c].content.split()[:6])} for c in labelled]
    return {"id": qid, "kind": kind, "split": split, "question": f"question {qid}?",
            "expected_outcome": "answer", "reference_answer": "ref", "source": "new",
            "passages": passages, **extra}


def _set(*questions):
    return {"schema_version": 1, "set_id": "graded-test", "version": 1, "tier": "proxy",
            "label_status": "ai_checked", "label_note": gs.AI_CHECKED_NOTE, "written_by": "m",
            "corpus": {"titles": [PAPER, OTHER]}, "questions": list(questions)}


def _run(label, per_question, k=12):
    """A run file in which each question's ranked list is the given chunk ids."""
    return {"runs": [{"config": {"label": label, "retrieval_limit": 10}, "questions": [
        {"question_id": qid, "ranked": [{"rank": n, "chunk_id": c, "record_id": 1, "page": 1}
                                        for n, c in enumerate(ids[:k], 1)]}
        for qid, ids in per_question.items()]}]}


class Scripted:
    def __init__(self, *replies):
        self.replies, self.calls = list(replies), []

    def generate(self, system, user):
        self.calls.append(json.loads(user))
        return self.replies.pop(0)


def _grades(*grades):
    return json.dumps({"grades": [{"passage": n, "grade": g} for n, g in enumerate(grades, 1)]})


def _pool(data, *runs, k=10):
    ranked = pl.merge_runs([(f"r{n}", r) for n, r in enumerate(runs)], k=k)
    return pl.plan(data, ranked, resolve, k=k)


# -- what is pooled -----------------------------------------------------------


def test_pooling_collects_exactly_the_unlabelled_top_ten_passages_across_configurations():
    data = _set(_q("q1", labelled=(1,)))
    first = _run("alpha", {"q1": [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12]})
    second = _run("beta", {"q1": [3, 20, 1, 21, 22, 23, 24, 25, 26, 27, 28]})
    pool = _pool(data, first, second)
    got = {c.chunk.chunk_id: c.configs for c in pool.candidates}
    assert set(got) == {2, 3, 4, 5, 6, 7, 8, 9, 10, 20, 21, 22, 23, 24, 25, 26, 27}
    assert 11 not in got and 12 not in got and 28 not in got
    assert got[3] == ("alpha", "beta")
    assert pool.skipped["labelled"] == 1
    assert len(pool.candidates) == len(got)


def test_a_passage_graded_zero_counts_as_labelled_and_is_not_asked_again():
    data = _set(_q("q1", labelled=(1,)))
    data["questions"][0]["passages"].append(
        {"record": PAPER, "page": 1, "grade": 0,
         "quote": " ".join(CHUNKS[2].content.split()[:6])})
    pool = _pool(data, _run("alpha", {"q1": [1, 2, 3]}))
    assert [c.chunk.chunk_id for c in pool.candidates] == [3]


def test_unreadable_passages_questions_without_passages_and_unknown_questions_are_counted_apart():
    data = _set(_q("q1"), _q("q2", kind="general-knowledge", labelled=(),
                             expected_outcome="answer"))
    run = _run("alpha", {"q1": [1, 99, 2], "q2": [4, 5], "q9": [6]})
    pool = _pool(data, run)
    assert [c.chunk.chunk_id for c in pool.candidates] == [2]
    assert pool.skipped["unreadable"] == 1
    assert pool.skipped["not_pooled"] == 2
    assert pool.skipped["unknown_question"] == 1


def test_a_run_without_ranked_passages_by_chunk_id_is_refused():
    old = {"runs": [{"config": {"label": "old"}, "questions": [{"question_id": "q1"}]}]}
    with pytest.raises(pl.PoolingError, match="no ranked passages"):
        pl.ranked_ids(old)


def test_two_run_files_cannot_share_a_configuration_label():
    run = _run("alpha", {"q1": [1]})
    with pytest.raises(pl.PoolingError, match="two run files"):
        pl.merge_runs([("a", run), ("b", run)])


def test_the_quote_names_the_chunk_and_not_the_text_overlapping_it():
    shared = "the overlap sentence that the next chunk repeats word for word here today"
    chunk = _chunk(40, text=f"{shared} then a different ending about orbital periods in detail "
                            "and nothing else that anyone could confuse with it at all",
                   neighbours=[f"earlier words. {shared} and then more"])
    quote = pl.quote_for(chunk)
    assert quote and pl.normalize(quote) in pl.normalize(chunk.content)
    assert pl.normalize(quote) not in pl.normalize(chunk.neighbours[0])
    assert pl.quote_for(_chunk(41, text="too short")) is None


def test_a_chunk_with_no_page_is_not_pooled_because_a_label_needs_one():
    CHUNKS[50] = pl.Chunk(50, 1, PAPER, None, "a chunk with no recorded page number at all here")
    pool = _pool(_set(_q("q1")), _run("alpha", {"q1": [1, 50, 2]}))
    assert [c.chunk.chunk_id for c in pool.candidates] == [2]
    assert pool.skipped["no_page"] == 1


def test_the_estimate_covers_the_passage_text_not_only_its_id():
    data = _set(_q("q1"))
    run = _run("alpha", {"q1": [1, 2]})
    before = pl.pool_digest(data, _pool(data, run))
    original = CHUNKS[2]
    CHUNKS[2] = pl.Chunk(2, 1, PAPER, 1, original.content + " and a long new paragraph " * 50)
    try:
        assert pl.pool_digest(data, _pool(data, run)) != before
    finally:
        CHUNKS[2] = original


# -- grading -----------------------------------------------------------------


def _graded_record(data, pool, first, second):
    items = pl.items(data, pool)
    llms = {CHECKERS[0]: Scripted(*first), CHECKERS[1]: Scripted(*second)}
    todo = lc.pairs(items, CHECKERS)
    run = lc.run_check(todo, llms, max_calls=len(todo))
    est = lc.estimate(items, checkers=CHECKERS, prices=PRICES, max_output_tokens=400,
                      set_sha256=pl.pool_digest(data, pool), answer_model=ANSWER)
    return pl.make_record(data, pool, run, checkers=CHECKERS, answer_model=ANSWER,
                          estimate_id=est["estimate_id"], run_files=[]), llms


def test_the_graders_see_the_question_and_passages_and_never_a_grade_or_a_config():
    data = _set(_q("q1"))
    pool = _pool(data, _run("alpha", {"q1": [1, 2, 3]}))
    record, llms = _graded_record(data, pool, [_grades(2, 0)], [_grades(2, 0)])
    sent = llms[CHECKERS[0]].calls[0]
    assert sent["question"] == "question q1?"
    assert [p["n"] for p in sent["passages"]] == [1, 2]
    assert "alpha" not in json.dumps(sent) and "grade" not in json.dumps(sent)
    assert record["calls"] == 2


def test_agreed_grades_join_the_set_as_a_new_version_and_a_disagreement_stays_unlabelled():
    data = _set(_q("q1"))
    pool = _pool(data, _run("alpha", {"q1": [1, 2, 3, 4]}))
    record, _ = _graded_record(data, pool, [_grades(2, 0, 1)], [_grades(2, 1, 1)])
    summary = pl.agreement(record)
    assert [a["chunk_id"] for a in summary["agreed"]] == [2, 4]
    assert [d["chunk_id"] for d in summary["disagreements"]] == [3]
    new, report = pl.apply_pool(data, record)
    assert new["version"] == 2 and data["version"] == 1
    added = new["questions"][0]["passages"][1:]
    assert [(p["grade"], p["pooled"]) for p in added] == [(2, True), (1, True)]
    assert report["disagreements"] == 1 and report["added"] == {0: 0, 1: 1, 2: 1}
    chunk3 = CHUNKS[3]
    assert pl.grade_of(new["questions"][0], chunk3) is None
    assert pl.grade_of(new["questions"][0], CHUNKS[2]) == 2
    assert new["pooling"][0]["parent_version"] == 1
    assert new["label_status"] == "ai_checked" and gs.validate_set(new)["leaks"] == []


def test_a_grade_of_zero_is_kept_because_it_is_what_makes_a_distractor_known():
    data = _set(_q("q1"))
    pool = _pool(data, _run("alpha", {"q1": [1, 2]}))
    record, _ = _graded_record(data, pool, [_grades(0)], [_grades(0)])
    new, report = pl.apply_pool(data, record)
    assert report["added"][0] == 1
    assert pl.grade_of(new["questions"][0], CHUNKS[2]) == 0


def test_a_failed_checker_leaves_passages_ungraded_and_blocks_apply_unless_dropped():
    data = _set(_q("q1"))
    pool = _pool(data, _run("alpha", {"q1": [1, 2]}))
    record, _ = _graded_record(data, pool, ["not json"], [_grades(2)])
    assert len(pl.agreement(record)["unchecked"]) == 1
    with pytest.raises(pl.PoolingError, match="ungraded"):
        pl.apply_pool(data, record)
    new, report = pl.apply_pool(data, record, drop_unchecked=True)
    assert len(new["questions"][0]["passages"]) == 1 and report["unchecked"] == 1


def test_a_pool_for_another_version_of_the_set_is_refused():
    data = _set(_q("q1"))
    pool = _pool(data, _run("alpha", {"q1": [1, 2]}))
    record, _ = _graded_record(data, pool, [_grades(2)], [_grades(2)])
    changed = copy.deepcopy(data)
    changed["questions"][0]["question"] = "different?"
    with pytest.raises(pl.PoolingError, match="another version"):
        pl.apply_pool(changed, record)


# -- held out ----------------------------------------------------------------


def test_re_scoring_after_pooling_never_changes_a_questions_part():
    data = _set(_q("q1", split="development"), _q("q2", split="held_out", labelled=(5,)),
                _q("q3", split="held_out", labelled=(6,)))
    pool = _pool(data, _run("alpha", {"q1": [1, 2, 3], "q2": [5, 7, 8], "q3": [6, 9]}))
    record, _ = _graded_record(data, pool, [_grades(2, 2), _grades(1, 0), _grades(2)],
                               [_grades(2, 2), _grades(1, 0), _grades(2)])
    new, report = pl.apply_pool(data, record)
    assert {q["id"]: q["split"] for q in new["questions"]} == \
        {q["id"]: q["split"] for q in data["questions"]}
    assert sum(report["added"].values()) == 5
    assert gs.split_digests(new)["held_out"] != gs.split_digests(data)["held_out"]


def test_a_passage_that_would_sit_in_both_parts_is_withheld_not_moved():
    text = "a sentence both questions would quote from the very same paper about clusters"
    data = _set(_q("q1", split="development"), _q("q2", split="held_out", labelled=(5,)))
    data["questions"][0]["passages"].append(
        {"record": PAPER, "page": 1, "grade": 2, "quote": text})
    pool = _pool(data, _run("alpha", {"q2": [5, 7]}))
    pool = pl.Plan((pl.Candidate("q2", 1, CHUNKS[7], text, ("alpha",)),), pool.skipped, 10,
                   pool.configs)
    record, _ = _graded_record(data, pool, [_grades(2)], [_grades(2)])
    new, report = pl.apply_pool(data, record)
    assert report["withheld_to_avoid_a_leak"] == 1 and report["added"][2] == 0
    assert new["questions"][1]["split"] == "held_out"
    assert len(new["questions"][1]["passages"]) == 1


def test_a_grade_zero_that_would_collide_across_parts_is_withheld_and_does_not_block_the_rest():
    data = _set(_q("q1", split="development"), _q("q2", split="held_out", labelled=(5,)))
    data["questions"][0]["question"] = data["questions"][1]["question"] = "the same words?"
    data["questions"][0]["passages"][0]["record"] = OTHER
    pool = _pool(data, _run("alpha", {"q2": [5, 7]}))
    pool = pl.Plan((pl.Candidate("q2", 1, _chunk(7, title=OTHER), "words for the other paper "
                                  "that nobody has quoted", ("alpha",)),
                    pl.Candidate("q2", 2, CHUNKS[8], pl.quote_for(CHUNKS[8]), ("alpha",))),
                   pool.skipped, 10, pool.configs)
    record, _ = _graded_record(data, pool, [_grades(0, 0)], [_grades(0, 0)])
    new, report = pl.apply_pool(data, record)
    assert report["withheld_to_avoid_a_leak"] == 1 and report["added"][0] == 1


def test_resuming_grades_only_the_calls_not_yet_made():
    data = _set(_q("q1"))
    pool = _pool(data, _run("alpha", {"q1": [1, 2]}))
    record, _ = _graded_record(data, pool, [_grades(2)], ["oops"])
    items = pl.items(data, pool)
    todo = lc.pairs(items, CHECKERS, done=record)
    assert [(i.question_id, m) for i, m in todo] == [("q1", CHECKERS[1])]


# -- distractor share ----------------------------------------------------------


def test_the_distractor_share_is_graded_zero_over_graded_given_and_counts_the_rest_apart():
    data = _set(_q("q1", labelled=(1,)), _q("q2", labelled=(2,)))
    for q, chunk in (("q1", 3), ("q1", 4), ("q2", 5)):
        next(x for x in data["questions"] if x["id"] == q)["passages"].append(
            {"record": PAPER, "page": 1, "grade": 0,
             "quote": " ".join(CHUNKS[chunk].content.split()[:6])})
    finals = {"q1": [CHUNKS[1], CHUNKS[3], CHUNKS[4], CHUNKS[9]],
              "q2": [CHUNKS[2], CHUNKS[5]]}
    out = pl.distractor_share(data, finals, unnamed=1)
    assert (out["given"], out["graded"], out["irrelevant"]) == (6, 5, 3)
    assert out["ungraded"] == 2 and out["unnamed"] == 1
    assert out["share"] == pytest.approx(3 / 5)
    assert out["macro_share"] == pytest.approx((2 / 3 + 1 / 2) / 2)
    assert [r["question_id"] for r in out["by_question"]] == ["q1", "q2"]


def test_no_graded_passage_means_no_share_not_zero():
    out = pl.distractor_share(_set(_q("q1")), {"q1": [CHUNKS[9]]})
    assert out["share"] is None and out["macro_share"] is None and out["ungraded"] == 1


def test_questions_that_carry_no_passages_are_not_part_of_the_share():
    data = _set(_q("q1"), _q("q2", kind="general-knowledge", labelled=()))
    out = pl.distractor_share(data, {"q1": [CHUNKS[1]], "q2": [CHUNKS[2]]})
    assert out["questions"] == 1 and out["given"] == 1


def test_a_final_row_is_named_by_its_chunk_or_its_rank_and_a_section_mate_is_not():
    outcome = {"ranked": [{"rank": 1, "chunk_id": 11}, {"rank": 2, "chunk_id": 12}],
               "final": [{"chunk_id": 11}, {"rank": 2}, {"rank": None}]}
    assert pl.final_ids(outcome) == ([11, 12], 1)
