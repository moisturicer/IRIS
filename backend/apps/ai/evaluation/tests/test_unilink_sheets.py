"""Blind sheets and reading them back. Systems, texts and ratings are all made up."""

import json
from pathlib import Path

import pytest
from django.conf import settings

from apps.ai.evaluation import unilink_run as ur
from apps.ai.evaluation import unilink_sheets as sheets
from apps.ai.evaluation.unilink import SYSTEMS, judge_against_people

INPUTS = {f"i{i}": (f"Idea {i}", f"Text of idea {i}.") for i in range(3)}
DOCUMENTS = {f"p{i}": (f"Project {i}", f"Text of project {i}.") for i in range(6)} | {"d1": ("Paper", "Text of a paper.")}
PRACTICE = Path(settings.BASE_DIR).parent / "docs/evaluation/unilink/practice-v1.json"


def answer(teams, *, unilink=False):
    def suggestion(key, **more):
        return {"key": key, "reason": "", "input_quote": "", "their_quote": "", "gap": None, "coverage": "",
                "builds_on": None, **more}

    row = {"gaps": [], "offers": [], "papers": [], "verdicts": [], "more_to_consider": [], "gaps_seconds": 1,
           "matches_seconds": 1, "outside": [], "teams": [suggestion(k) for k in teams]}
    if unilink:
        row |= {"gaps": [{"type": "data", "what": "hourly levels", "quote": "", "question": "?"}],
                "offers": [{"type": "data", "what": "ten years of samples", "quote": ""}],
                "teams": [suggestion(k, gap=0, reason=f"{k} measures levels", input_quote="a", their_quote="b") for k in teams],
                "papers": [suggestion("d1", builds_on=True)],
                "verdicts": [{"gap": 0, "key": k, "offer": "levels", "coverage": c}
                             for k, c in [(t, "full") for t in teams] + [("p5", "none")]]}
    return row


@pytest.fixture
def run(tmp_path):
    pins = {"side": "development", "providers": "fake", "systems": list(SYSTEMS)}
    run = ur.RunFile.start(tmp_path / "r.jsonl", pins, run_id="r1", commit="c" * 40, cells=[], inputs=list(INPUTS), awards={},
                           queries=[], questions=[])
    for i in INPUTS:
        for system, row in (("similarity", answer(["p0", "p1"])), ("one_prompt", answer(["p1", "p2"])),
                            ("unilink", answer(["p1", "p3"], unilink=True))):
            run.add({"key": f"main|{system}|{i}", "result": row, "calls": 0, "usd": 0, "seconds": 1})
        run.add({"key": f"repeat|{i}", "usd": 0, "result": {"verdicts": [
            {**v, "again": v["coverage"]} for v in answer(["p1", "p3"], unilink=True)["verdicts"]]}})
    return run


def filled(sheet, rater, say):
    """A made-up rater's file. `say(item, question)` answers."""
    return {"schema": sheets.SCHEMA, "sheet_id": sheet["sheet_id"], "rater": rater, "answers": [
        {"item": i["id"], "answer": {q["name"]: say(i, q["name"]) for q in i["questions"]}, "seconds": 50, "note": ""}
        for i in sheet["items"]]}


def yes(item, name):
    return "full" if name == "coverage" else "yes"


def read(sheet, *files):
    return sheets.read_ratings(files, sheet["sheet_id"], sheets.questions_of(sheet))


def test_no_sheet_or_page_names_the_system_that_made_an_item(run):
    sheet, key = sheets.build(run, INPUTS, DOCUMENTS)
    for text in (json.dumps(sheet), sheets.page(sheet, "R1")):
        assert not any(name in text.lower() for name in (*SYSTEMS, "similarity", "one prompt", "system"))
    assert {ref["system"] for row in key["items"].values() for ref in row["refs"]} == set(SYSTEMS)
    # Nor do the shape, the questions or the order of a suggested team.
    teams = [i for i in sheet["items"] if i["kind"] == "team"]
    assert len({(tuple(i), tuple(p["heading"] for p in i["parts"]), json.dumps(i["questions"])) for i in teams}) == 1
    assert [i["id"] for i in sheet["items"]] == sorted(i["id"] for i in sheet["items"])


def test_a_team_two_systems_suggested_is_rated_once_and_counts_for_each(run):
    sheet, key = sheets.build(run, INPUTS, DOCUMENTS)
    teams = [i for i in sheet["items"] if i["kind"] == "team"]
    # p0, p1, p2 and p3 for each of three inputs; every system suggested two of them.
    assert len(teams) == 12

    def only_p1(item, name):
        return "yes" if "Project 1\n" in item["parts"][1]["text"] and item["kind"] == "team" else (
            "none" if name == "coverage" else "no")

    ratings = read(sheet, *[filled(sheet, r, only_p1) for r in ("R1", "R2", "R3")])
    found = sheets.results(key, sheet, ratings, run)["teams"]
    assert {s: [sorted(v) for v in rows.values()] for s, rows in found.items()} == {s: [[False, True]] * 3 for s in SYSTEMS}


def test_the_majority_counts_and_everything_people_rate_reaches_the_measures(run):
    sheet, key = sheets.build(run, INPUTS, DOCUMENTS)

    def no(item, name):
        return "none" if name == "coverage" else "no"

    ratings = read(sheet, filled(sheet, "R1", yes), filled(sheet, "R2", yes), filled(sheet, "R3", no))
    people = sheets.results(key, sheet, ratings, run)
    assert people["offers"] == {f"i{i}": [True] for i in range(3)}
    assert people["reasons"] == {f"i{i}": [True, True] for i in range(3)}
    assert people["gaps"]["unilink"]["i0"] == [{"real": True, "generic": True}] and people["gaps"]["one_prompt"]["i0"] == []
    # Two shown matches and one that was only judged, for each input.
    assert len(people["judge"]["verdicts"]) == 9 and set(people["judge"]["raters"]) == {"R1", "R2", "R3"}
    assert people["judge"]["raters"]["R3"]["i0|0|p5"] == "none"
    scored, text = ur.report(run, {}, people)
    assert {"offers_real", "gaps_real", "judge", "suggested_teams", "reasons_supported"} <= set(scored["measures"])
    assert text.count("Not measured") == 4


def test_two_offers_from_one_project_are_rated_once_and_steady_verdicts_count_as_steady(run):
    row = answer(["p1"], unilink=True)
    row["verdicts"] = [{"gap": 0, "key": "p1", "offer": o, "coverage": c} for o, c in (("maps", "none"), ("levels", "full"))]
    for i in INPUTS:
        run.add({"key": f"main|unilink|{i}", "result": row, "usd": 0})
        run.add({"key": f"repeat|{i}", "usd": 0, "result": {"verdicts": [
            {**v, "again": "partial" if i == "i2" and v["offer"] == "maps" else v["coverage"]} for v in row["verdicts"]]}})
    sheet, key = sheets.build(run, INPUTS, DOCUMENTS)
    people = sheets.results(key, sheet, read(sheet, *[filled(sheet, r, yes) for r in ("R1", "R2", "R3")]), run)
    assert people["reasons"] == {f"i{i}": [True] for i in range(3)}
    assert set(people["judge"]["verdicts"].values()) == {"full"}
    assert judge_against_people(**people["judge"])["changed_on_repeat"]["yes"] == 1


def test_a_sheet_made_for_another_run_is_refused(run):
    sheet, key = sheets.build(run, INPUTS, DOCUMENTS)
    ratings = read(sheet, *[filled(sheet, r, yes) for r in ("R1", "R2", "R3")])
    with pytest.raises(sheets.SheetError, match="another run"):
        sheets.results({**key, "run": "r0"}, sheet, ratings, run)


def test_results_need_three_raters_and_every_item(run):
    sheet, key = sheets.build(run, INPUTS, DOCUMENTS)
    two = [filled(sheet, r, yes) for r in ("R1", "R2")]
    with pytest.raises(sheets.SheetError, match="three raters, not 2"):
        sheets.results(key, sheet, read(sheet, *two), run)
    third = filled(sheet, "R3", yes)
    third["answers"].pop()
    with pytest.raises(sheets.SheetError, match="R3: 1"):
        sheets.results(key, sheet, read(sheet, *two, third), run)


def test_a_file_for_another_sheet_or_with_an_unknown_answer_is_refused(run):
    sheet, _ = sheets.build(run, INPUTS, DOCUMENTS)
    with pytest.raises(sheets.SheetError, match="another sheet"):
        read(sheet, filled(sheet, "R1", yes) | {"sheet_id": "other"})
    with pytest.raises(sheets.SheetError, match="two files from R1"):
        read(sheet, filled(sheet, "R1", yes), filled(sheet, "R1", yes))
    with pytest.raises(sheets.SheetError, match="no valid answer"):
        read(sheet, filled(sheet, "R1", lambda i, n: "maybe"))


def test_a_cap_draws_evenly_over_the_inputs_and_never_from_the_teams(run):
    sheet, key = sheets.build(run, INPUTS, DOCUMENTS, most={"match": 3, "judged": 0})
    matches = [key["items"][i["id"]]["input"] for i in sheet["items"] if i["kind"] == "match"]
    assert sorted(matches) == ["i0", "i1", "i2"] and not any(i["kind"] == "judged" for i in sheet["items"])
    assert set(key["items"]) == {i["id"] for i in sheet["items"]}
    with pytest.raises(sheets.SheetError, match="never sampled"):
        sheets.build(run, INPUTS, DOCUMENTS, most={"team": 3})


def test_raters_see_the_same_items_in_their_own_order_with_teams_before_matches(run):
    sheet, _ = sheets.build(run, INPUTS, DOCUMENTS)
    first, second = (sheets.for_rater(sheet, r)["items"] for r in ("R1", "R2"))
    assert first != second and {i["id"] for i in first} == {i["id"] for i in second}
    kinds = [i["kind"] for i in first]
    assert kinds == sorted(kinds, key=sheets.RATED.index)


def test_text_from_an_award_cannot_become_part_of_the_page(run):
    hostile = {k: ("</script><script>alert(1)</script>", "<img src=x>") for k in INPUTS}
    page = sheets.page(sheets.build(run, hostile, DOCUMENTS)[0], "R1")
    assert page.count("</script>") == 1 and "<img" not in page and "default-src 'none'" in page


def test_agreement_says_when_to_rewrite_the_guide(run):
    sheet, _ = sheets.build(run, INPUTS, DOCUMENTS)
    order = {i["id"]: n for n, i in enumerate(sheet["items"])}

    def split(shift):
        return lambda item, name: ("full" if name == "coverage" else "yes") if (order[item["id"]] + shift) % 2 else (
            "none" if name == "coverage" else "no")

    same = sheets.agreement(sheet, read(sheet, *[filled(sheet, r, split(0)) for r in ("R1", "R2", "R3")]))
    assert same["team: useful"] == {"alpha": 1.0, "items": 12, "verdict": "good"}
    apart = sheets.agreement(sheet, read(sheet, filled(sheet, "R1", split(0)), filled(sheet, "R2", split(1))))
    assert apart["team: useful"]["alpha"] < 0 and apart["team: useful"]["verdict"].startswith("rewrite the guide")


def test_times_are_reported_by_kind(run):
    sheet, _ = sheets.build(run, INPUTS, DOCUMENTS)
    found = sheets.times(sheet, read(sheet, filled(sheet, "R1", yes)))
    assert found["mean"] == 50 and found["kinds"]["team"] == {"median": 50, "mean": 50, "answers": 12}


@pytest.fixture
def marked(tmp_path):
    """Four awards marked against the fixed list: two yes, one no, and one the model couldn't mark."""
    def need(i):
        item = ur.EvalInput(f"a{i}", "", "", "")
        return ur.HiddenNeed(f"a{i}", "UK", "data", f"thing {i}", item, item)

    run = ur.RunFile.start(tmp_path / "m.jsonl", {"side": "development", "systems": []}, run_id="r2", cells=[], inputs=[],
                           awards={}, queries=[], questions=[])
    for i in range(3):
        run.add({"key": f"marks|fixed_list|a{i}", "usd": 0, "result": {"named": i < 2, "asked": True}})
        run.add({"key": f"marks|found|a{i}", "usd": 0, "result": {"named": False, "asked": False}})
    run.add({"key": "marks|fixed_list|a3", "error": "ValueError", "usd": 0})
    return run, [need(i) for i in range(4)]


def test_two_people_repeat_the_models_marks_and_make_the_ones_it_could_not(marked):
    run, awards = marked
    sheet, key = sheets.marks_sheet(run, awards)
    # An empty list was never put to the model, so it isn't on the sheet.
    assert sorted(i["parts"][0]["text"] for i in sheet["items"]) == [f"thing {i}" for i in range(4)]

    def agrees(item, name):
        return "no" if item["parts"][0]["text"] == "thing 2" else "yes"

    ratings = read(sheet, filled(sheet, "R1", agrees), filled(sheet, "R2", agrees))
    assert sheets.marks_agreement(key, ratings) == {"agree": 6, "of": 6, "share": 1.0}
    assert sheets.marks_by_hand(key, ratings, run)[0] == {"fixed_list|a3": True}
    with pytest.raises(sheets.SheetError, match="two people"):
        sheets.marks_agreement(key, read(sheet, filled(sheet, "R1", agrees)))


def test_below_85_percent_people_mark_them_all(marked):
    run, awards = marked

    def differs(item, name):
        return "no"

    some, key = sheets.marks_sheet(run, awards, count=2)
    with pytest.raises(sheets.SheetError, match="below 85%.*--all-marks"):
        ratings = read(some, filled(some, "R1", differs), filled(some, "R2", differs))
        sheets.marks_by_hand(key, ratings, run)
    whole, key = sheets.marks_sheet(run, awards, count=None)
    ratings = read(whole, filled(whole, "R1", differs), filled(whole, "R2", differs))
    marks, note = sheets.marks_by_hand(key, ratings, run)
    assert marks == {f"fixed_list|a{i}": False for i in range(4)} and "theirs are used" in note


# ── the practice items in the repository ──

def test_there_are_ten_practice_items_of_every_kind_with_valid_answers():
    data = json.loads(PRACTICE.read_text(encoding="utf-8"))
    sheet, key = sheets.practice(data)
    kinds = [i["kind"] for i in sheet["items"]]
    assert {k: kinds.count(k) for k in kinds} == dict.fromkeys(("offer", "gap", "team", "match", "paper"), 10)
    assert "Made up for practice" in data["note"]
    author = filled(sheet, "A1", lambda item, name: key["items"][item["id"]]["refs"][0]["answer"][name])
    assert sheets.to_discuss(sheet, key, read(sheet, author)) == []
    assert not any(row["why"] in sheets.page(sheet, "R1") for row in data["items"])


def test_every_practice_quote_is_in_the_text_it_quotes():
    data = json.loads(PRACTICE.read_text(encoding="utf-8"))
    for row in data["items"]:
        if row["kind"] == "match":
            assert row["input_quote"] in data["projects"][row["project"]]["text"], row
            assert row["their_quote"] in data["projects"][row["other"]]["text"], row
