"""Collecting, resuming and scoring a run. Systems, awards and marks are all made up."""

import json

import pytest

from apps.ai.evaluation import unilink_run as ur
from apps.ai.evaluation.unilink import SEARCH_ARMS, MeasureError
from apps.ai.evaluation.unilink_benchmarks import Query
from apps.ai.evaluation.unilink_corpus import Corpus, Project, checksum
from apps.ai.evaluation.unilink_systems import (
    CHAT, Answer, Document, EvalInput, FoundGap, PlannedCall, Suggestion, Verdict,
)

CALL = PlannedCall(CHAT, "vendor/strong", 1000, 100)
POOL = [Document(f"p{i}", f"Project {i}", "text", "social") for i in range(5)]
PAPERS = [Document(f"d{i}", f"Paper {i}", "text", "social") for i in range(8)]
INPUTS = [EvalInput(f"i{i}", f"Idea {i}", "text", "earth") for i in range(3)]


class Meter(ur.Meter):
    def __init__(self):
        self.made = 0

    def calls(self):
        return self.made

    def usd(self):
        return self.made * 0.01


class Fake:
    """Stands in for any system, and for UniLink's gap finder, judge and searcher."""

    def __init__(self, name, meter, *, fail=(), teams=("p1", "p2")):
        self.name, self.meter, self.fail, self.teams, self.asked = name, meter, set(fail), teams, []

    def planned(self, item):
        return [CALL]

    def answer(self, item, pool, papers):
        self.meter.made += 1
        self.asked.append(item.key)
        if item.key in self.fail:
            raise TimeoutError
        return Answer(gaps=(FoundGap("data", "water levels", "text", "Which levels?"),),
                      teams=tuple(Suggestion(k) for k in self.teams),
                      papers=(Suggestion("d1", builds_on=True), Suggestion("d2")),
                      verdicts=(Verdict(0, "p1", "levels", "full"), Verdict(0, "p2", "maps", "none")),
                      more_to_consider=("a budget",), gaps_seconds=5, matches_seconds=9)

    def find_gaps(self, item):
        return (FoundGap("data", "water levels", "", "Which?"),) if item.title == "without" else ()

    def judge(self, item, gap, offers):
        return ["full"] * len(offers)

    def rank(self, query, documents):
        keys = [d.key for d in documents]
        return {arm: keys if arm == "reranked" else keys[::-1] for arm in SEARCH_ARMS}


class Marker:
    def __init__(self):
        self.sent = []

    def generate(self, system, user):
        self.sent.append(user)
        return json.dumps({"named": "water levels" in user.split("THE LIST")[1]})


def award(i, country="UK"):
    return ur.HiddenNeed(f"a{i}", country, "data", "observed water levels",
                         EvalInput(f"a{i}", "without", "x", "earth"), EvalInput(f"a{i}", "whole", "x", "earth"))


def pins(**extra):
    return {"side": "development", "providers": "fake", "systems": ["similarity", "one_prompt", "unilink"],
            **extra}


def start(path, cells, *, awards=(), queries=(), questions=(), inputs=INPUTS, **extra):
    return ur.RunFile.start(path, pins(**extra), run_id="r1", commit="c" * 40, cells=[c.key for c in cells],
                            inputs=[i.key for i in inputs], awards={a.key: a.country for a in awards},
                            queries=list(queries), questions=list(questions))


def systems(meter, **kw):
    return [Fake("similarity", meter), Fake("one_prompt", meter), Fake("unilink", meter, **kw)]


def test_the_estimate_adds_up_by_hand_and_a_missing_price_is_not_zero():
    cells = [ur.Cell("main", "x", (CALL, CALL), None), ur.Cell("marks", "y", (PlannedCall(CHAT, "other/m", 500, 10),), None)]
    known = {"vendor/strong": (3.0, 15.0), "other/m": (1.0, 2.0)}
    found = ur.estimate(cells, [CALL], known)
    # 3 calls of 1,000 in and 100 out at $3 and $15, and one of 500 and 10 at $1 and $2.
    assert found["calls"] == 4 and found["usd"] == pytest.approx(3 * 0.0045 + 0.00052)
    assert ur.estimate(cells, [CALL], {"other/m": (1, 2)})["usd"] is None
    assert ur.estimate(cells, [], {})["unpriced"] == ["other/m", "vendor/strong"]


def test_a_run_stops_before_the_cell_that_would_pass_the_call_limit(tmp_path):
    meter = Meter()
    cells = ur.main_cells(systems(meter), INPUTS, POOL, PAPERS)
    run = start(tmp_path / "r.jsonl", cells)
    with pytest.raises(ur.CapReached, match="4 calls made, 1 planned, limit 4"):
        ur.collect(cells, run, meter, call_cap=4)
    assert meter.made == 4 and len(ur.unfinished(run)) == 5
    with pytest.raises(ur.RunError, match="5 cells never finished"):
        ur.results(run, {})


def test_a_crashed_run_continues_where_it_stopped(tmp_path):
    meter, path = Meter(), tmp_path / "r.jsonl"
    cells = ur.main_cells(systems(meter), INPUTS, POOL, PAPERS)
    with pytest.raises(ur.CapReached):
        ur.collect(cells, start(path, cells), meter, call_cap=4)
    with path.open("ab") as file:
        file.write(b'{"key": "main|one_prompt|i1", "resu')

    run = ur.RunFile.resume(path, pins())
    ur.collect(cells, run, meter, call_cap=99)
    assert meter.made == 9 and ur.unfinished(run) == []
    assert ur.RunFile.read(path).results() == run.results()
    assert sum(run.costs().values()) == pytest.approx(0.09)


def test_a_run_never_continues_as_a_different_one(tmp_path):
    path = tmp_path / "r.jsonl"
    start(path, [])
    with pytest.raises(ur.RunError, match="code, side changed"):
        ur.RunFile.resume(path, pins(code="new", side="test"))
    with pytest.raises(ur.RunError, match="exists"):
        start(path, [])


def test_shared_work_is_held_to_the_call_limit_too(tmp_path):
    meter, run = Meter(), start(tmp_path / "r.jsonl", [])
    step = ur.Step((CALL, CALL), lambda: setattr(meter, "made", meter.made + 2))
    with pytest.raises(ur.CapReached, match="while preparing: 2 calls made, 2 planned, limit 3"):
        ur.prepare([step, step], run, meter, call_cap=3)
    assert meter.made == 2 and sum(run.costs().values()) == pytest.approx(0.02)

    def down():
        raise TimeoutError
    with pytest.raises(ur.RunError, match="preparing failed with TimeoutError"):
        ur.prepare([ur.Step((), down)], run, meter, call_cap=3)


def test_a_failure_is_tried_once_more_and_then_counts_as_a_miss(tmp_path):
    meter, path = Meter(), tmp_path / "r.jsonl"
    group = systems(meter, fail=["i1"])
    cells = ur.main_cells(group, INPUTS, POOL, PAPERS)
    run = start(path, cells)
    ur.collect(cells, run, meter, call_cap=99)
    assert ur.unfinished(run) == ["main|unilink|i1"]
    for _ in range(3):
        ur.collect(cells, run, meter, call_cap=99)
    assert group[2].asked.count("i1") == 2 and ur.unfinished(run) == []

    found = ur.results(run, {})
    assert found["runs"][1]["gaps_seconds"] == float("inf") and found["runs"][1]["usd"] == pytest.approx(0.02)
    assert ur.answers(run)["unilink"]["i1"]["teams"] == []


def test_a_vendor_that_is_down_stops_the_run(tmp_path):
    meter = Meter()
    cells = ur.main_cells([Fake("unilink", meter, fail=["i0", "i1", "i2"])], [*INPUTS, *INPUTS], POOL, PAPERS)
    with pytest.raises(ur.RunError, match="3 cells failed in a row, the last with TimeoutError"):
        ur.collect(cells, start(tmp_path / "r.jsonl", cells), meter, call_cap=99)


def test_hidden_needs_are_marked_against_three_lists_without_saying_which(tmp_path):
    awards = [award(1), award(2, "US")]
    marker, finder = Marker(), Fake("unilink", Meter())
    cells = ur.hidden_cells(finder, finder.planned, awards) + ur.mark_cells(marker, "other/m", awards)
    run = start(tmp_path / "r.jsonl", cells, awards=awards, inputs=(), systems=[])
    ur.collect(cells, run, ur.Meter(), call_cap=99)
    # The whole award lists no gap, so it needs no call.
    assert len(marker.sent) == 4
    assert not any(word in sent for sent in marker.sent for word in ("UniLink", "unilink", "fixed", "alarm"))
    assert ur.results(run, {})["hidden"] == {
        "a1": {"country": "UK", "found": True, "fixed_list": False, "false_alarm": False},
        "a2": {"country": "US", "found": True, "fixed_list": False, "false_alarm": False}}


def test_a_gap_search_that_failed_never_counts_for_unilink(tmp_path):
    awards, marker = [award(1)], Marker()

    class Down(Fake):
        def find_gaps(self, item):
            raise TimeoutError

    finder = Down("unilink", Meter())
    cells = ur.hidden_cells(finder, finder.planned, awards)
    marks = ur.mark_cells(marker, "other/m", awards)
    run = start(tmp_path / "r.jsonl", cells + marks, awards=awards, inputs=(), systems=[])
    for _ in range(2):
        ur.collect(cells, run, ur.Meter(), call_cap=99)
    ur.collect(marks, run, ur.Meter(), call_cap=99)
    assert ur.results(run, {})["hidden"]["a1"] == {
        "country": "UK", "found": False, "fixed_list": False, "false_alarm": True}


def test_people_supply_a_mark_the_model_could_not(tmp_path):
    awards, finder, marker = [award(1)], Fake("unilink", Meter()), Marker()
    marker.generate = lambda system, user: "no idea"
    cells = ur.hidden_cells(finder, finder.planned, awards) + ur.mark_cells(marker, "other/m", awards)
    run = start(tmp_path / "r.jsonl", cells, awards=awards, inputs=(), systems=[])
    for _ in range(2):
        ur.collect(cells, run, ur.Meter(), call_cap=99)
    with pytest.raises(MeasureError, match="2 hidden needs have no mark"):
        ur.results(run, {})
    people = {"marks": {"found|a1": True, "fixed_list|a1": False}}
    assert ur.results(run, {}, people)["hidden"]["a1"] == {
        "country": "UK", "found": True, "fixed_list": False, "false_alarm": False}


def test_a_shorter_test_keeps_the_same_number_of_each_kind():
    awards = [Project(f"{c}:{i}", "t", "x", "ecology", c, (), ()) for c in ("UK", "US") for i in range(3)]
    ideas = [{"key": f"idea:{i}", "title": "T", "text": "x"} for i in range(3)]
    rows = [{"key": r["key"], "field": "education", "sha256": checksum("T", "x")} for r in ideas]
    lock = {"inputs": {"test": {"main": [a.key for a in awards], "volunteer": {"ideas": rows}}}}
    corpus = Corpus(awards, [])
    kept = ur.main_inputs(lock, corpus, "test", ideas, each=2)
    assert [i.key for i in kept] == ["UK:0", "UK:1", "US:0", "US:1", "idea:0", "idea:1"]
    assert kept[-1].field == "education" and len(ur.main_inputs(lock, corpus, "test", ideas)) == 9


@pytest.mark.parametrize("reply", ["yes", "{}", '{"named": "true"}', ""])
def test_a_mark_that_is_not_a_yes_or_no_is_refused(reply):
    with pytest.raises(ValueError):
        ur.read_mark(reply)


def test_the_search_rank_is_the_right_papers_place(tmp_path):
    documents = {d.key: d for d in PAPERS}
    queries = [Query("q1", "text", "f", "s", ("d2",), ("d0", "d1", "gone"))]
    fake = Fake("unilink", Meter())
    cells = ur.search_cells(fake, lambda q: [CALL], queries, documents)
    run = start(tmp_path / "r.jsonl", cells, queries=["q1"], inputs=(), systems=[])
    ur.collect(cells, run, ur.Meter(), call_cap=99)
    assert ur.results(run, {})["search"] == {"keyword": {"q1": 1}, "meaning": {"q1": 1}, "merged": {"q1": 1},
                                             "reranked": {"q1": 3}}


def test_papers_to_build_on_leave_out_the_questions_own_paper(tmp_path):
    meter = Meter()
    pair = [Fake("similarity", meter), Fake("unilink", meter)]
    cells = ur.paper_cells(pair, lambda s, q: [CALL], [Query("q1", "text", "f", "d1", ("d2",), ())], PAPERS)
    run = start(tmp_path / "r.jsonl", cells, questions=["q1"], inputs=(), systems=[])
    ur.collect(cells, run, meter, call_cap=99)
    found = ur.results(run, {"q1": ("d2",)})["papers"]
    assert found["top"] == {"similarity": {"q1": ["d2"]}, "unilink": {"q1": ["d2"]}}
    assert found["marks"] == {"q1": []}


def test_papers_without_unilink_are_not_measured_and_not_failed(tmp_path):
    fake = Fake("similarity", Meter())
    cells = ur.paper_cells([fake], lambda s, q: [CALL], [Query("q1", "text", "f", "d1", ("d2",), ())], PAPERS)
    run = start(tmp_path / "r.jsonl", cells, questions=["q1"], inputs=(), systems=["similarity"])
    ur.collect(cells, run, ur.Meter(), call_cap=99)
    assert "| Papers to build on | Not measured | – |" in ur.report(run, {"q1": ("d2",)})[1]


def test_the_judge_is_asked_again_about_its_own_verdicts(tmp_path):
    meter = Meter()
    group = systems(meter)
    cells = ur.main_cells(group, INPUTS, POOL, PAPERS) + ur.repeat_cells(group[2], lambda i: [CALL], INPUTS, POOL)
    run = start(tmp_path / "r.jsonl", cells)
    ur.collect(cells, run, meter, call_cap=99)
    assert [(v["coverage"], v["again"]) for v in ur.by_stage(run, "repeat")["i0"]["verdicts"]] == [
        ("full", "full"), ("none", "full")]


def test_a_project_nobody_gave_the_system_is_reported_as_a_breach(tmp_path):
    meter = Meter()
    cells = ur.main_cells(systems(meter, teams=("p1", "private")), INPUTS[:1], POOL, PAPERS)
    run = start(tmp_path / "r.jsonl", cells, inputs=INPUTS[:1])
    ur.collect(cells, run, meter, call_cap=99)
    scored, text = ur.report(run, {})
    assert scored["measures"]["access_breaches"]["breaches"] == [{"cell": "main|unilink|i0", "outside": ["private"]}]
    assert "| Access breaches | 1 | **Failed** |" in text


def test_the_report_has_a_row_for_every_planned_measure_and_says_a_fake_run_measures_nothing(tmp_path):
    meter = Meter()
    cells = ur.main_cells(systems(meter), INPUTS, POOL, PAPERS)
    run = start(tmp_path / "r.jsonl", cells)
    ur.collect(cells, run, meter, call_cap=99)
    text = ur.report(run, {})[1]
    assert text.count("Not measured") == 9 and "this measures nothing" in text
    assert "100.0% of 3 runs within every limit | Passed" in text
    assert "3 ideas over 3 inputs" in text
    assert "by UniLink's own judge: 3 of 3" in text


def test_scoring_reads_the_file_and_no_system(tmp_path):
    meter, path = Meter(), tmp_path / "r.jsonl"
    cells = ur.main_cells(systems(meter), INPUTS, POOL, PAPERS)
    run = start(path, cells)
    ur.collect(cells, run, meter, call_cap=99)
    assert ur.report(ur.RunFile.read(path), {}) == ur.report(run, {}) and meter.made == 9
