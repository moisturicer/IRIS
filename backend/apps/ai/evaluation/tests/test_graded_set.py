"""IR-1430: the graded question set's schema, minimums, split and lock. Pure."""

import copy

import pytest

from apps.ai.evaluation import graded_set as gs

PAPER = "A Paper About Galaxy Clusters"
OTHER = "Another Paper On Quantum Filters"


def _passage(quote, grade=2, record=PAPER, page=3):
    return {"record": record, "page": page, "quote": quote, "grade": grade}


def _question(qid, kind="mechanism", split="development", **extra):
    base = {
        "id": qid, "kind": kind, "split": split,
        "question": f"how heavy are these groupings, case {qid}?",
        "expected_outcome": "answer",
        "passages": [_passage(f"the quoted sentence {qid[::-1]} about clusters")],
        "reference_answer": "A reference answer.",
        "source": "new",
    }
    if kind in gs.NO_PASSAGE_KINDS:
        base["passages"] = []
        base["expected_outcome"] = gs.NO_PASSAGE_KINDS[kind]
    if kind in gs.FOLLOW_UP_KINDS:
        base["history"] = ["which paper studies galaxy clusters?"]
        base["resolved_question"] = "what does the cluster paper find?"
    base.update(extra)
    return base


def _set(questions, **extra):
    data = {
        "schema_version": gs.SCHEMA_VERSION, "set_id": "graded-test", "version": 1,
        "tier": "proxy", "label_status": "ai_drafted", "written_by": "model/x",
        "corpus": {"snapshot_id": "proxy-test", "titles": [PAPER, OTHER]},
        "questions": questions,
    }
    data.update(extra)
    return data


def _validate(data, **kw):
    kw.setdefault("min_labelled", 1)
    kw.setdefault("min_per_kind", 1)
    kw.setdefault("kinds", ("mechanism",))
    return gs.validate_set(data, **kw)


def _five(kind="mechanism"):
    """Five questions, two held out: 40% of five is two."""
    return [_question(f"{kind}-{n}", kind=kind, split="held_out" if n < 2 else "development")
            for n in range(5)]


def test_a_minimal_set_is_valid():
    report = _validate(_set(_five()))
    assert report["errors"] == [], report["errors"]
    assert report["ok"]
    assert report["counts"]["mechanism"] == {"development": 3, "held_out": 2}


def test_the_fifteen_kinds_are_the_existing_ten_plus_the_five_adr_079_names():
    assert set(gs.NEW_KINDS) == {"table-number", "figure", "multi-passage", "misspelled",
                                 "taglish"}
    assert len(gs.KINDS) == 15
    assert set(gs.NEW_KINDS) <= set(gs.KINDS)
    assert set(gs.NO_PASSAGE_KINDS) < set(gs.KINDS)


def test_every_question_needs_its_kind_outcome_reference_and_source():
    questions = _five()
    del questions[0]["reference_answer"]
    questions[1]["kind"] = "poetry"
    questions[2]["expected_outcome"] = "maybe"
    questions[3]["source"] = ""
    errors = _validate(_set(questions))["errors"]
    assert any("mechanism-0" in e and "reference_answer" in e for e in errors)
    assert any("mechanism-1" in e and "unknown kind" in e for e in errors)
    assert any("mechanism-2" in e and "expected_outcome" in e for e in errors)
    assert any("mechanism-3" in e and "source" in e for e in errors)


def test_a_passage_carries_a_corpus_title_a_page_a_real_quote_and_a_grade():
    questions = _five()
    questions[0]["passages"][0]["grade"] = 3
    questions[1]["passages"][0]["record"] = "A Paper Not In The Corpus"
    questions[2]["passages"][0]["quote"] = "too short"
    questions[3]["passages"][0]["page"] = 0
    errors = _validate(_set(questions))["errors"]
    assert any("mechanism-0" in e and "grade" in e for e in errors)
    assert any("mechanism-1" in e and "not a corpus title" in e for e in errors)
    assert any("mechanism-2" in e and "too short" in e for e in errors)
    assert any("mechanism-3" in e and "page" in e for e in errors)


def test_an_answerable_question_needs_a_passage_that_directly_answers_it():
    questions = _five()
    questions[0]["passages"][0]["grade"] = 1
    errors = _validate(_set(questions))["errors"]
    assert any("mechanism-0" in e and "grade 2" in e for e in errors)


def test_kinds_without_passages_carry_none_and_their_own_outcome():
    questions = _five("off-corpus-research")
    questions[0]["passages"] = [_passage("an unexpected passage about clusters here")]
    questions[1]["expected_outcome"] = "answer"
    errors = _validate(_set(questions), kinds=("off-corpus-research",))["errors"]
    assert any("off-corpus-research-0" in e and "no passages" in e for e in errors)
    assert any("off-corpus-research-1" in e and "refuse" in e for e in errors)


def test_follow_ups_carry_their_earlier_turns_and_a_resolved_question():
    questions = _five("follow-up-after-grounded")
    del questions[0]["history"]
    questions[1]["resolved_question"] = ""
    errors = _validate(_set(questions), kinds=("follow-up-after-grounded",))["errors"]
    assert any("follow-up-after-grounded-0" in e and "history" in e for e in errors)
    assert any("follow-up-after-grounded-1" in e and "resolved_question" in e for e in errors)


def test_several_passage_kinds_need_two_passages_that_directly_answer():
    multi = _five("multi-passage")
    for q in multi:
        q["passages"].append(_passage(f"a second needed sentence {q['id'][::-1]} here"))
    multi[0]["passages"][1]["grade"] = 1
    cross = _five("cross-paper")
    for q in cross:
        q["passages"].append(_passage(f"the other paper's sentence {q['id'][::-1]}", record=OTHER))
    cross[0]["passages"][1]["record"] = PAPER
    errors = _validate(_set(multi + cross), kinds=("multi-passage", "cross-paper"))["errors"]
    assert any("multi-passage-0" in e and "two passages" in e for e in errors)
    assert any("cross-paper-0" in e and "two papers" in e for e in errors)
    assert not any(e.startswith(("multi-passage-1:", "cross-paper-1:")) for e in errors), errors


def test_minimums_are_counted_per_kind_and_over_labelled_questions():
    report = gs.validate_set(_set(_five()), min_labelled=6, min_per_kind=6,
                             kinds=("mechanism", "figure"))
    errors = report["errors"]
    assert any("mechanism" in e and "fewer than 6" in e for e in errors)
    assert any("figure" in e and "fewer than 6" in e for e in errors)
    assert any("labelled" in e and "fewer than 6" in e for e in errors)


def test_the_held_out_part_is_forty_percent_of_each_kind():
    questions = _five()
    questions[0]["split"] = "development"
    errors = _validate(_set(questions))["errors"]
    assert any("mechanism" in e and "held out" in e for e in errors)


def test_a_question_already_used_for_tuning_stays_in_development():
    questions = _five()
    questions[0]["source"] = "proxy_starter:q01"
    errors = _validate(_set(questions))["errors"]
    assert any("mechanism-0" in e and "development" in e for e in errors)


def test_content_words_ignore_question_words_and_fold_simple_endings():
    assert gs.content_words("What does the paper find about clusters?") == {"paper", "find",
                                                                           "clust"}
    assert gs.content_words("Ano yung sample size ng study nila?") == {"sampl", "size", "study"}


def test_short_tokens_with_a_digit_are_content_words():
    assert gs.content_words("is the H3 node 16 nm?") == {"h3", "node", "16"}


def test_a_question_shares_a_content_word_with_its_quotes_or_its_paper_title():
    shared = _question("a", question="how massive are the clusters?")
    titled = _question("b", question="what does the galaxy work conclude?")
    clean = _question("c", question="how heavy are these groupings?")
    assert gs.shares_content_word(shared)
    assert gs.shares_content_word(titled)
    assert not gs.shares_content_word(clean)


def test_a_third_of_each_passage_kind_must_share_no_content_word():
    questions = _five()
    for q in questions:
        q["question"] = f"how massive are the clusters in {q['id']}?"
    report = _validate(_set(questions))
    assert any("mechanism" in e and "no content word" in e for e in report["errors"])
    for q in questions[:2]:
        q["question"] = f"how heavy are these groupings, case {q['id']}?"
    report = _validate(_set(questions))
    assert not any("no content word" in e for e in report["errors"]), report["errors"]
    assert report["unshared"]["mechanism"] == {"unshared": 2, "of": 5}


def test_a_paper_and_question_pair_never_appears_in_both_parts():
    questions = _five()
    questions[3]["passages"] = copy.deepcopy(questions[0]["passages"])
    report = _validate(_set(questions))
    assert report["leaks"]
    assert any("leak" in e for e in report["errors"])


def test_assign_splits_is_deterministic_keeps_tuned_questions_in_development_and_never_leaks():
    questions = [_question(f"q{n}") for n in range(20)]
    for q in questions:
        del q["split"]
    questions[0]["source"] = "proxy_starter:q01"
    questions[7]["passages"] = copy.deepcopy(questions[0]["passages"])
    first = gs.assign_splits(copy.deepcopy(questions))
    assert first == gs.assign_splits(copy.deepcopy(questions))
    split = {q["id"]: q["split"] for q in first}
    assert split["q0"] == split["q7"] == "development"
    assert sum(s == "held_out" for s in split.values()) == 8
    assert gs.leaks(first) == []


def test_split_digests_change_when_a_held_out_question_changes_and_not_otherwise():
    data = _set(_five())
    before = gs.split_digests(data)
    reordered = _set(list(reversed(data["questions"])))
    assert gs.split_digests(reordered) == before
    data["questions"][0]["reference_answer"] = "Edited."
    after = gs.split_digests(data)
    assert after["held_out"] != before["held_out"]
    assert after["development"] == before["development"]


def test_a_lock_needs_an_ai_checked_set_and_detects_any_later_edit():
    data = _set(_five())
    record = {"set_sha256": "abc", "checkers": ["a/x", "b/y"], "answer_model": "c/z"}
    with pytest.raises(gs.GradedSetError, match="ai_checked"):
        gs.make_lock(data, label_check=record)
    data.update(label_status="ai_checked", label_note=gs.AI_CHECKED_NOTE,
                label_check={"record_sha256": gs._digest(record)})
    lock = gs.make_lock(data, label_check=record)
    assert gs.check_lock(data, lock) == []
    assert lock["note"] == gs.AI_CHECKED_NOTE
    data["questions"][4]["question"] = "an edited development question?"
    assert gs.check_lock(data, lock) == ["development"]
    lock["held_out"] = "0" * 64
    assert "lock_sha256" in gs.check_lock(data, lock)


def test_a_lock_detects_a_set_applied_from_another_label_check():
    data = _set(_five())
    record = {"set_sha256": "abc", "checkers": ["a/x", "b/y"], "answer_model": "c/z"}
    data.update(label_status="ai_checked", label_note=gs.AI_CHECKED_NOTE,
                label_check={"record_sha256": gs._digest(record)})
    lock = gs.make_lock(data, label_check=record)
    data["label_check"]["record_sha256"] = "0" * 64
    assert gs.check_lock(data, lock) == ["label_check_sha256"]


def test_an_ai_checked_set_must_say_so_in_those_words():
    data = _set(_five(), label_status="ai_checked", label_note="checked")
    errors = _validate(data)["errors"]
    assert any(gs.AI_CHECKED_NOTE in e for e in errors)


def test_only_the_proxy_tier_is_accepted():
    errors = _validate(_set(_five(), tier="institutional"))["errors"]
    assert any("proxy" in e for e in errors)
