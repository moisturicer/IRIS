"""IR-1430: labels resolve against the database, and a checker is sent only readable text."""

import pytest

from apps.ai.management.commands.eval_graded_set import passage_lookup, resolve_labels
from apps.ai.tests.corpus import make_record, make_user
from apps.records.models import PipelineStatus

pytestmark = [pytest.mark.db_required, pytest.mark.django_db]

TEXT = "The survey counted forty two dwarf galaxies inside the cluster core region."
QUOTE = "forty two dwarf galaxies inside the cluster"


def _data(title, quote, page=4):
    return {"questions": [{"id": "g1", "passages": [
        {"record": title, "page": page, "quote": quote, "grade": 2}]}]}


def test_a_label_resolves_only_when_its_quote_is_on_its_page(embedder, space):
    make_record(title="Published Paper", text=TEXT, embedder=embedder, space=space)
    assert resolve_labels(_data("Published Paper", QUOTE)) == []
    wrong_page = resolve_labels(_data("Published Paper", QUOTE, page=9))
    assert wrong_page and "page" in wrong_page[0]
    assert resolve_labels(_data("Published Paper", "a quote that is nowhere in it"))
    assert resolve_labels(_data("Missing Paper", QUOTE))


def test_a_checker_is_sent_text_only_from_papers_the_reader_can_read(embedder, space):
    owner = make_user("owner@cit.edu")
    reader = make_user("reader@cit.edu")
    make_record(title="Published Paper", text=TEXT, embedder=embedder, space=space)
    make_record(title="Private Draft", text=TEXT, embedder=embedder, space=space,
                status=PipelineStatus.DRAFT, owner=owner)
    lookup = passage_lookup(reader)
    assert QUOTE in lookup("Published Paper", 4, QUOTE)
    assert lookup("Private Draft", 4, QUOTE) is None
