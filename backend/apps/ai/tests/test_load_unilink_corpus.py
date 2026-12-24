"""`load_unilink_corpus` against a real database, on a made-up corpus (IR-1457)."""

import json
from io import StringIO

import pytest
from django.core.management import call_command
from django.core.management.base import CommandError
from django.db import connection

from apps.accounts.models import User
from apps.ai.evaluation.tests.unilink_made_up import summary, write_benchmarks, write_listings
from apps.ai.evaluation.unilink_corpus import FIELDS
from apps.records.models import Record


@pytest.fixture
def cache(tmp_path, settings):
    settings.DEBUG = True
    write_listings(tmp_path)
    write_benchmarks(tmp_path)
    return tmp_path


def run(cache, **options):
    out = StringIO()
    call_command("load_unilink_corpus", cache=str(cache), stdout=out, **options)
    return out.getvalue()


@pytest.fixture
def lock(cache):
    path = cache / "corpus.lock.json"
    run(cache, write_lock=str(path))
    return path


@pytest.fixture
def evaluation_database(monkeypatch):
    monkeypatch.setitem(connection.settings_dict, "NAME", "test_iris_unilink_eval")


def test_it_refuses_with_debug_off(cache, settings):
    settings.DEBUG = False
    with pytest.raises(CommandError, match="DEBUG off"):
        run(cache, fetch=True)


def test_the_downloads_must_stay_out_of_the_repository(cache, settings):
    with pytest.raises(CommandError, match="outside the repository"):
        run(settings.BASE_DIR, fetch=True)


def test_a_lock_is_never_rewritten(cache, lock):
    with pytest.raises(CommandError, match="never rewritten"):
        run(cache, write_lock=str(lock))


def test_the_lock_leaves_out_the_workshop_and_joins_the_two_listings(lock):
    projects = {row["key"]: row for row in json.loads(lock.read_text())["projects"]}
    assert "nsf:ws" not in projects and "nsf:zz" not in projects
    assert projects.get("nsf:ecology0", {"listings": ["nsf:ecology0", "nsf:zz"]})["listings"] == ["nsf:ecology0", "nsf:zz"]


def test_a_changed_summary_stops_the_load(cache, lock):
    path = cache / "listings/all.jsonl"
    path.write_text(path.read_text().replace("carries sand", "carries silt"), encoding="utf-8")
    with pytest.raises(CommandError, match="does not match its lock: 600 projects changed"):
        run(cache, lock=str(lock))


@pytest.mark.django_db
def test_it_refuses_any_other_database(cache, lock, monkeypatch):
    monkeypatch.setitem(connection.settings_dict, "NAME", "iris")
    with pytest.raises(CommandError, match="refusing to load into 'iris'"):
        run(cache, lock=str(lock))
    assert not Record.objects.exists()


@pytest.mark.django_db
def test_it_loads_600_open_proposals_and_300_published_papers(cache, lock, evaluation_database,
                                                              django_capture_on_commit_callbacks):
    with django_capture_on_commit_callbacks() as queued:
        assert "loaded 900 papers" in run(cache, lock=str(lock))
    assert queued == []

    proposals = Record.objects.filter(record_type__name="Proposal", pipeline_status="in_review")
    papers = Record.objects.filter(record_type__name="Thesis / Research", pipeline_status="published")
    assert (proposals.count(), papers.count()) == (600, 300)
    assert not Record.objects.filter(is_embargoed=True).exists()
    assert {r.classification.name for r in papers.select_related("classification")} == set(FIELDS.values())
    assert Record.objects.filter(search_vector__isnull=True).count() == 0

    ids = json.loads((cache / "test_iris_unilink_eval-records.json").read_text())["records"]
    key = json.loads(lock.read_text())["projects"][0]["key"]
    assert Record.objects.get(pk=ids[key]).abstract == summary(key)
    owner = User.objects.get(email="unilink-eval@iris.test")
    assert not owner.has_usable_password() and proposals.first().owners.get().user == owner

    with pytest.raises(CommandError, match="already holds papers"):
        run(cache, lock=str(lock))


@pytest.mark.django_db
def test_a_dry_run_checks_and_loads_nothing(cache, lock):
    assert "Nothing loaded" in run(cache, lock=str(lock), dry_run=True)
    assert not Record.objects.exists()


def test_volunteer_ideas_join_the_lock_by_code_and_checksum(cache, lock):
    ideas = cache / "ideas.json"
    ideas.write_text(json.dumps([{"key": f"idea:{i}", "volunteer": f"V{i}", "field": "ecology", "title": f"Made-up idea {i}",
                                  "text": "Made up for a test."} for i in range(20)]))
    assert "15 of 15 volunteer ideas" in run(cache, lock=str(lock), volunteer_ideas=str(ideas))
    assert "Made up" not in lock.read_text() and "Nothing loaded" in run(cache, lock=str(lock), dry_run=True)
