"""Reading and splitting the two benchmarks, on made-up files of the same shape."""

import httpx
import pytest

from apps.ai.evaluation import unilink_benchmarks as bench
from apps.ai.evaluation.tests.unilink_made_up import AUTHORS, write, write_benchmarks
from apps.ai.evaluation.unilink_corpus import CorpusError


@pytest.fixture
def cache(tmp_path):
    write_benchmarks(tmp_path)
    return tmp_path


def test_scholarcatalyst_is_split_57_and_150_with_no_author_on_both_sides(cache):
    lock = bench.lock_benchmark("scholarcatalyst", cache, AUTHORS)
    assert (len(lock["development"]), len(lock["test"])) == (57, 150)
    author = {q.key: AUTHORS[q.source] for q in bench.scholarcatalyst(cache)}
    assert not {author[k] for k in lock["development"]} & {author[k] for k in lock["test"]}
    assert "narrow" not in lock["test"] + lock["development"]


def test_a_paper_with_no_authors_read_stops_the_split(cache):
    with pytest.raises(CorpusError, match="no authors read for 2 questions, e.g. p0"):
        bench.lock_benchmark("scholarcatalyst", cache, {k: v for k, v in AUTHORS.items() if k != "p0"})


def test_cpr_takes_five_and_ten_from_every_field_with_no_base_paper_on_both_sides(cache):
    lock = bench.lock_benchmark("cpr", cache, {})
    source = {q.key: (q.field, q.source) for q in bench.cpr(cache)}
    for side, size in (("development", 5), ("test", 10)):
        fields = [source[k][0] for k in lock[side]]
        assert {fields.count(f) for f in set(fields)} == {size} and len(set(fields)) == 26
    assert not {source[k] for k in lock["development"]} & {source[k] for k in lock["test"]}


def test_documents_say_when_an_abstract_is_missing(cache):
    assert bench.documents("cpr", cache, {"1", "2"}) == {"1": ("A", ""), "2": ("B", "Text")}
    assert bench.documents("scholarcatalyst", cache, {"d3"}) == {"d3": ("T3", "B3")}


def test_a_changed_file_is_named(cache):
    lock = {"benchmarks": {"cpr": bench.lock_benchmark("cpr", cache, {})}}
    assert bench.benchmark_problems(lock, cache) == []
    write(cache / "cpr/papers.jsonl", [])
    assert bench.benchmark_problems(lock, cache) == ["cpr: papers.jsonl changed since the lock"]


def test_a_download_asks_for_the_pinned_revision_and_keeps_what_is_there(tmp_path):
    asked = []
    client = httpx.Client(transport=httpx.MockTransport(
        lambda r: asked.append(r.url.path) or httpx.Response(200, content=b"{}\n")))
    (tmp_path / "cpr").mkdir()
    (tmp_path / "cpr/eval.jsonl").write_text("kept")
    bench.download("cpr", tmp_path, client)
    assert asked == [f"/datasets/CPR-Dataset/CPR-Dataset/resolve/{bench.BENCHMARKS['cpr']['revision']}/eval/papers.jsonl"]
    assert (tmp_path / "cpr/eval.jsonl").read_text() == "kept"
