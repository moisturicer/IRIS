import pytest

from apps.ai.evaluation import page_misses as pm

QUOTE = "incremental writes interfere with foreground reads in flash"
INTRO = "Writes can also block reads, as the introduction says."


def _chunk(cid, page, content, *pages):
    return {"id": cid, "record_id": 7, "page": page, "content": content,
            "bboxes": [{"page": p} for p in (pages or (page,))]}


def _classify(citations, *, failed=False, **kw):
    labels = {"questions": [{"id": "g1", "kind": "near-duplicate", "split": "development",
                             "passages": [{"record": "P", "page": 3, "quote": QUOTE, "grade": 2},
                                          {"record": "P", "page": 9, "quote": "x", "grade": 1}]}]}
    run = {"access": {"title_to_id": {"P": 7}},
           "scores": {"agent": [{"id": "g1", "correctness": 1.0, "failed": failed}]},
           "rows": {"agent": {"g1": {"turns": [{"runtime_run_id": "r",
                                                "public_answer": {"citations": citations}}]}}}}
    chunks = [_chunk(1, 3, f"Start. {QUOTE}.", 3, 4), _chunk(2, 1, INTRO),
              _chunk(3, 2, "Tail of page two, then page three.", 2, 3)]
    [entry] = pm.classify(labels, run, chunks, **kw)
    return entry


def _cite(page, text, record=7):
    return {"record_id": record, "page": page, "text": text}


@pytest.mark.parametrize("citations, cause", [
    ([_cite(3, QUOTE)], "hit"),
    ([], "no_citation"),
    ([_cite(3, QUOTE, record=8)], "other_paper"),
    ([_cite(1, INTRO)], "other_passage"),
    ([_cite(2, "Tail of page two")], "cited_passage_spans_page"),
])
def test_each_expected_page_gets_one_mechanical_cause(citations, cause):
    assert _classify(citations)["cause"] == cause


def test_a_label_hit_can_open_a_page_without_the_words():
    texts = {7: [["intro"], ["two"], ["heading only"], [QUOTE]]}
    entry = _classify([_cite(3, QUOTE)], page_texts=texts)
    assert (entry["hit"], entry["word_pages"], entry["opens_words"]) == (True, [4], False)
    assert pm.summarize([entry])["label_hits_without_words"] == 1


def test_shown_says_whether_the_model_was_given_the_passage():
    assert _classify([_cite(1, INTRO)], shown=[{"run": "r", "chunk": 1}])["shown"] is True
    assert _classify([_cite(1, INTRO)], shown=[{"run": "r", "chunk": 2}])["shown"] is False


def test_a_failed_case_is_counted_apart_from_the_misses():
    summary = pm.summarize([_classify([], failed=True)])
    assert (summary["failed"], summary["missed"]) == (1, 0)


def test_words_are_found_across_a_line_break_and_a_hyphen():
    assert pm.word_pages(QUOTE, [["incremental wri-\ntes interfere with fore-\nground reads in flash"]]) == {1}


def test_every_miss_needs_a_verdict():
    entry = _classify([])
    with pytest.raises(ValueError):
        pm.summarize([entry], {"g2:7": {"cause": "wrong_paper"}})
    assert pm.summarize([entry], {"g1:7": {"cause": "wrong_paper"}})["verdicts"] == {"wrong_paper": 1}
