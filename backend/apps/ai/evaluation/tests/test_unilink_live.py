"""UniLink run by its evaluation through the product's own code (IR-1457). Every text here is made up."""

import json

import pytest
from django.db import connection

from apps.ai.composition import CompositionRoot, use_composition_root
from apps.ai.evaluation import unilink_database as database
from apps.ai.evaluation.unilink_live import UniLink
from apps.ai.evaluation.unilink_rehearsal import RehearsalModel
from apps.ai.evaluation.unilink_systems import (
    Document, EvalInput, SystemUnavailable, UniLinkPlan, run_input,
)
from apps.ai.models.unilink import ProfileItemEmbedding, UniLinkSubmission, WorkProfile
from apps.ai.providers.fakes import DeterministicEmbeddingProvider, ScriptedReranker
from apps.ai.unilink.formats import StepFailed
from apps.records.models import Record

pytestmark = pytest.mark.django_db

ITEM = EvalInput("ukri:1", "Flood forecasts", "We will forecast floods from rainfall. We need river level readings.",
                 "hydrology", own="ukri:1")
POOL = [
    Document("ukri:1", "Flood forecasts", ITEM.text, "hydrology"),
    Document("ukri:2", "Flood gauges", "Our gauges record river level readings. They run all year.", "hydrology"),
    Document("nsf:3", "River stations", "We record river level readings at twelve stations. We lack a forecast.", "ecology"),
    Document("nsf:4", "Old manuscripts", "We scan old manuscripts in a library. We need better lamps.", "history"),
    Document("nsf:5", "Rainfall radar", "Our radar maps rainfall every hour. We need river level readings too.", "physics"),
]
PAPERS = [Document("plos:1", "Forecasting floods", "Floods were forecast from rainfall. Longer records are needed.", "ecology"),
          Document("plos:2", "Bird song", "Birds sing earlier in spring. Cities were not studied.", "ecology")]


class Model(RehearsalModel):
    def __init__(self):
        self.sent = []

    def generate(self, system, user):
        self.sent.append(user)
        return super().generate(system, user)


@pytest.fixture
def evaluation_database(settings, monkeypatch):
    settings.AI_UNILINK_ENABLED = True
    settings.AI_PROVIDER_ADMISSION = "off"
    monkeypatch.setitem(connection.settings_dict, "NAME", "test_iris_unilink_eval")


@pytest.fixture
def model():
    model = Model()
    with use_composition_root(CompositionRoot(
            embedder=DeterministicEmbeddingProvider(), reranker=ScriptedReranker(), llm=model)):
        yield model


@pytest.fixture
def loaded(evaluation_database):
    owner = database.account(database.OWNER, "Evaluation")
    Record.objects.bulk_create([database.project(d.title, d.text, owner) for d in POOL]
                               + [database.paper(d.title, d.text, owner) for d in PAPERS])


@pytest.fixture
def connect(tmp_path, loaded, model):
    return lambda made_by="model a", **more: UniLink(
        UniLinkPlan("m", "e", "r"), PAPERS, cache=tmp_path, made_by={"model": made_by}, **more)


@pytest.fixture
def unilink(connect):
    system = connect()
    assert system.prepare(POOL) == {"unread": []}
    system.prepare_papers(PAPERS)
    return system


def test_a_whole_run_goes_through_the_product_and_comes_back_whole(unilink):
    stored = run_input(unilink, ITEM, POOL, PAPERS)
    [gap], [offer] = stored["gaps"], stored["offers"]
    assert gap["quote"] == "We need river level readings." and offer["quote"] == "We will forecast floods from rainfall."
    assert {t["key"] for t in stored["teams"]} <= {"nsf:3", "nsf:4", "nsf:5"} and stored["outside"] == []
    texts = {d.key: d.text for d in (*POOL, *PAPERS)}
    assert all(t["input_quote"] in ITEM.text and t["their_quote"] in texts[t["key"]] for t in stored["teams"])
    assert stored["teams"][0]["coverage"] == "full" and stored["teams"][0]["gap"] == 0
    # Every offer judged is kept, the refused ones too.
    assert sorted(v["key"] for v in stored["verdicts"]) == ["nsf:3", "nsf:4", "nsf:5"]
    assert sorted(v["coverage"] for v in stored["verdicts"]) == ["full", "none", "partial"]
    assert [p["builds_on"] for p in stored["papers"]] == [True, False]
    assert stored["more_to_consider"] == ("Made-up question?",)
    assert 0 <= stored["gaps_seconds"] <= stored["matches_seconds"]
    assert not UniLinkSubmission.objects.exists()


def test_a_project_it_was_not_given_never_reaches_the_model(unilink, model):
    model.sent.clear()
    run_input(unilink, ITEM, POOL, PAPERS[:1])
    sent = "\n".join(model.sent)
    assert "twelve stations" in sent and "Our gauges record" not in sent and "Birds sing" not in sent


def test_a_doubted_verdict_counts_as_the_lower_one(unilink, model, monkeypatch):
    asked = []

    def wavering(user):
        reply = RehearsalModel._judge(model, user)
        asked.append(user)
        for verdict in reply["verdicts"]:
            verdict["coverage"] = "partial" if len(asked) % 2 else "none"
        return reply

    monkeypatch.setattr(model, "_judge", wavering, raising=False)
    assert {v["coverage"] for v in run_input(unilink, ITEM, POOL, PAPERS)["verdicts"]} == {"none"}


def test_gaps_alone_are_found_in_the_text_given_and_not_the_stored_one(unilink, model):
    model.sent.clear()
    without = EvalInput("ukri:1", ITEM.title, "We will forecast floods from rainfall. Maps are drawn weekly.", ITEM.field, "ukri:1")
    [gap] = unilink.find_gaps(without)
    assert gap.quote == "Maps are drawn weekly." and gap.question
    assert not any("river level" in text for text in model.sent)


def test_the_same_offers_are_judged_again(unilink):
    stored = run_input(unilink, ITEM, POOL, PAPERS)
    by_key = {d.key: d for d in POOL}
    offers = [(v["offer"], by_key[v["key"]]) for v in stored["verdicts"]]
    [gap] = unilink.find_gaps(ITEM)
    again = unilink.judge(ITEM, gap, offers)
    assert len(again) == len(offers) == 3 and set(again) <= {"full", "partial", "none"}


def test_the_products_search_ranks_a_benchmarks_papers_and_leaves_nothing_behind(unilink):
    papers = [Document("a", "River level stations", "", ""), Document("b", "Lamps for old books", "We tested lamps.", ""),
              Document("c", "Rainfall radar", "Radar maps the rainfall over a river.", ""), Document("d", "Rivers", "", "")]
    before = Record.objects.with_deleted().count()
    found = unilink.rank("river level stations", papers)
    assert set(found) == {"keyword", "meaning", "merged", "reranked"}
    assert found["keyword"][0] == found["meaning"][0] == found["reranked"][0] == "a"
    assert "b" not in found["keyword"] and sorted(found["meaning"]) == ["a", "b", "c"]
    assert Record.objects.with_deleted().count() == before


def test_with_no_projects_only_the_papers_are_looked_for(unilink, model):
    more = [*PAPERS, Document("s2:9", "River floods", "River floods were forecast once. Rain was not used.", "")]
    unilink.prepare_papers(more)
    model.sent.clear()
    stored = run_input(unilink, EvalInput("q1", "", "How are river floods forecast?", "x"), [], more)
    assert {p["key"] for p in stored["papers"]} == {"plos:1", "plos:2", "s2:9"} and stored["teams"] == ()
    assert len(model.sent) == 1


def test_a_resumed_run_does_not_pay_for_a_reading_twice(unilink, connect, model):
    assert ProfileItemEmbedding.objects.count() == 2 * len(POOL)
    model.sent.clear()
    again = connect()
    again.prepare(POOL)
    assert model.sent == []


def test_another_models_readings_are_never_used_or_dropped_unasked(unilink, connect):
    with pytest.raises(SystemUnavailable, match="another model or version.*--read-again"):
        connect("model b")
    assert WorkProfile.objects.count() == len(POOL)
    other = connect("model b", read_again=True)
    assert WorkProfile.objects.count() == len(POOL)  # Nothing goes until the run really starts.
    other.prepare(POOL[:1])
    assert WorkProfile.objects.count() == 1


def test_a_project_the_model_garbles_is_named_and_left_out(connect, model, monkeypatch):
    read = model._read
    monkeypatch.setattr(model, "_read", lambda user: {} if "manuscripts" in user else read(user), raising=False)
    system = connect()
    assert system.prepare(POOL) == {"unread": ["nsf:4"]}
    assert "nsf:4" not in {v["key"] for v in run_input(system, ITEM, POOL, PAPERS)["verdicts"]}


def test_a_run_whose_search_lost_its_vendor_is_a_failure_and_not_a_result(unilink, monkeypatch):
    from apps.ai.providers.errors import ErrorKind
    from apps.ai.providers.voyage import VoyageError

    def down(*args):
        raise VoyageError("down", kind=ErrorKind.NETWORK)

    monkeypatch.setattr(ScriptedReranker, "rerank", down)
    with pytest.raises(StepFailed):
        run_input(unilink, ITEM, POOL, PAPERS)
    with pytest.raises(StepFailed):
        unilink.rank("river", PAPERS)


def test_it_refuses_any_other_database(connect, monkeypatch):
    monkeypatch.setitem(connection.settings_dict, "NAME", "iris")
    with pytest.raises(SystemUnavailable, match="refusing to run UniLink in 'iris'"):
        connect()
    assert Record.objects.count() == len(POOL) + len(PAPERS)


def test_a_missing_corpus_is_said_plainly(connect):
    with pytest.raises(SystemUnavailable, match="doesn't hold this corpus"):
        connect().prepare([Document("nsf:6", "Never loaded", "Never loaded at all.", "x")])


def test_the_marker_names_who_made_the_readings(unilink, tmp_path):
    assert json.loads((tmp_path / "test_iris_unilink_eval-readings.json").read_text()) == {"model": "model a"}
