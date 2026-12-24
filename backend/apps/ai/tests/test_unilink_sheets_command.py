"""`unilink_sheets` from the practice file to the discussion, and the hidden-need checks (IR-1457)."""

import json
from io import StringIO

import pytest
from django.conf import settings
from django.core.management import call_command
from django.core.management.base import CommandError

from apps.ai.evaluation import unilink_corpus as corpora
from apps.ai.evaluation.tests.unilink_made_up import write_benchmarks, write_listings

PRACTICE = str(settings.BASE_DIR.parent / "docs/evaluation/unilink/practice-v1.json")


def run(*args, **options):
    out = StringIO()
    call_command("unilink_sheets", *args, stdout=out, **options)
    return out.getvalue()


def send_back(folder, rater, say, name="back"):
    """A made-up rater's file. `say(item, question)` answers."""
    sheet = json.loads((folder / "sheet.json").read_text(encoding="utf-8"))
    path = folder / f"{name}-{rater}.json"
    path.write_text(json.dumps({"sheet_id": sheet["sheet_id"], "rater": rater, "answers": [
        {"item": i["id"], "answer": {q["name"]: say(i, q["name"]) for q in i["questions"]}, "seconds": 200}
        for i in sheet["items"]]}))
    return str(path)


def test_practice_from_the_page_to_what_to_discuss(tmp_path):
    out = tmp_path / "practice"
    said = run(practice=PRACTICE, raters="R1,R2,R3", out=str(out))
    assert "50 items" in said and "0.6 to 1.0 hours" in said
    assert sorted(p.name for p in out.iterdir()) == ["R1.html", "R2.html", "R3.html", "key.json", "sheet.json"]
    key = json.loads((out / "key.json").read_text(encoding="utf-8"))["items"]

    def author(item, name):
        return key[item["id"]]["refs"][0]["answer"][name]

    def contrary(item, name):
        return {"yes": "no", "no": "yes"}[author(item, name)] if item["kind"] == "offer" else author(item, name)

    said = run(send_back(out, "R1", author), send_back(out, "R2", contrary), read=str(out))
    assert "R1: 50 of 50 items" in said and said.count("To discuss, offer") == 10 and said.count("To discuss") == 10
    assert "rewrite the guide and practise again" in said and "drop to 30 test inputs" in said


@pytest.mark.parametrize("raters", ["", "Maria", "R1,R1"])
def test_raters_have_codes_and_not_names(tmp_path, raters):
    with pytest.raises(CommandError, match="never names"):
        run(practice=PRACTICE, raters=raters, out=str(tmp_path / "s"))


def test_sheets_stay_outside_the_repository_and_are_never_overwritten(tmp_path):
    with pytest.raises(CommandError, match="outside the repository"):
        run(practice=PRACTICE, raters="R1", out=str(settings.BASE_DIR / "sheets"))
    run(practice=PRACTICE, raters="R1", out=str(tmp_path / "s"))
    with pytest.raises(CommandError, match="already holds a sheet"):
        run(practice=PRACTICE, raters="R1", out=str(tmp_path / "s"))


def test_a_refused_hidden_need_is_replaced_and_the_rest_are_signed(tmp_path, settings):
    settings.DEBUG = True
    write_listings(tmp_path)
    write_benchmarks(tmp_path)
    lock, out = tmp_path / "corpus.lock.json", tmp_path / "needs"
    call_command("load_unilink_corpus", cache=str(tmp_path), write_lock=str(lock), stdout=StringIO())
    before = json.loads(lock.read_text())["inputs"]["development"]["hidden"]
    where = {"lock": str(lock), "cache": str(tmp_path)}
    assert "30 items (30 need)" in run(needs="development", raters="R1", out=str(out), **where)

    key = json.loads((out / "key.json").read_text())["items"]
    refused = before[0]["key"]
    answers = send_back(out, "R1", lambda item, name: "no" if key[item["id"]]["input"] == refused else "yes")
    assert "29 needs accepted, 1 replaced, 121 still to check" in run(answers, read=str(out), apply_needs=True, **where)

    after = json.loads(lock.read_text())
    rows = after["inputs"]["development"]["hidden"]
    assert corpora.lock_problems(after) == [] and after["refused_needs"] == [refused]
    assert rows[0]["key"] != refused and rows[0]["checked_by"] is None
    assert [r["checked_by"] for r in rows[1:]] == ["R1"] * 29 and [r["key"] for r in rows[1:]] == [r["key"] for r in before[1:]]
