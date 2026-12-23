"""One author's plan, analysed under the live access rules (IR-1455).

Real rows, a scripted model, no vendor.
"""

import pytest

from apps.ai.composition import CompositionRoot, use_composition_root
from apps.ai.tests.corpus import make_user, released_for_ai
from apps.ai.unilink.formats import MODEL_UNAVAILABLE, NO_LONGER_ALLOWED, StepFailed
from apps.ai.unilink.service import analyse
from apps.ai.unilink.tests.fakes import ScriptedModel
from apps.ai.unilink.types import SimilarProject, Work
from apps.records.models import PipelineStatus, Record

pytestmark = pytest.mark.django_db

PLAN = Work("Flood warnings", "We will predict floods from river levels in Cebu.")
READ = {"problem": "Floods arrive unannounced.", "problem_plain": "Floods surprise people.",
        "offers": [], "stated_needs": [], "likely_offers": [], "open_ends": []}
EDIT = {"gaps": [{"from": [0], "importance": "critical", "question": "Where will levels come from?",
                  "plain": "River level data", "ideal_offer": "River level readings"}],
        "usual": [], "general": []}


def gaps(*seen_in):
    return {"requirements": [{
        "type": "data", "what": "River level readings",
        "implied_by": "predict floods from river levels in Cebu", "covered_by": None,
        "seen_in": list(seen_in),
    }], "usual_needs": [], "general_needs": []}


def paper(title, status=PipelineStatus.PUBLISHED, **fields):
    return Record.objects.create(title=title, abstract="A.", pipeline_status=status, **fields)


class Deactivating(ScriptedModel):
    """Deactivates the owner while answering call number ``during``."""

    def __init__(self, owner, during, *replies):
        super().__init__(*replies)
        self.owner, self.during = owner, during

    def generate(self, system, user):
        reply = super().generate(system, user)
        if len(self.calls) == self.during:
            type(self.owner).objects.filter(pk=self.owner.pk).update(is_active=False)
        return reply


def run(model, owner, similar=(), **kwargs):
    with use_composition_root(CompositionRoot(llm=model)):
        return analyse(owner.pk, PLAN, similar, **kwargs)


def test_a_plan_is_read_and_its_gap_found():
    result = run(ScriptedModel(READ, gaps(), EDIT), make_user("a@iris.test"))
    assert result.reading.problem == "Floods arrive unannounced."
    assert [gap.what for gap in result.report.gaps] == ["River level readings"]


@pytest.mark.parametrize("during, step", [(1, "gaps"), (2, "edit"), (3, "edit")])
def test_deactivating_the_owner_stops_the_next_send_and_the_result(during, step):
    owner = make_user("a@iris.test")
    model = Deactivating(owner, during, READ, gaps(), EDIT)
    with pytest.raises(StepFailed) as failed:
        run(model, owner)
    assert (failed.value.step, failed.value.reason) == (step, NO_LONGER_ALLOWED)
    assert len(model.calls) == during


def test_the_caller_can_withdraw_the_text():
    model = ScriptedModel(READ)
    with pytest.raises(StepFailed, match=NO_LONGER_ALLOWED):
        run(model, make_user("a@iris.test"), still_open=lambda: False)
    assert model.calls == []


def test_a_task_with_no_model_fails_its_step_before_anything_is_sent(settings):
    settings.LLM_UNILINK_READ_MODEL = "vendor/model"
    settings.LLM_UNILINK_READ_API_KEY = "k"
    settings.LLM_UNILINK_GAPS_MODEL = ""
    with use_composition_root(CompositionRoot()), pytest.raises(StepFailed) as failed:
        analyse(make_user("a@iris.test").pk, PLAN)
    assert (failed.value.step, failed.value.reason) == ("gaps", MODEL_UNAVAILABLE)


def test_only_similar_projects_the_owner_may_open_and_ai_may_read_are_sent():
    open_paper = released_for_ai(paper("Open"))
    embargoed = paper("Embargoed")
    # Its owner may open their own draft, but only published papers are sent.
    owner = make_user("a@iris.test")
    draft = released_for_ai(paper("Draft", PipelineStatus.DRAFT, added_by=owner))
    similar = [SimilarProject(r.pk, r.title, f"{r.title} used sensors.")
               for r in (open_paper, embargoed, draft)]
    model = ScriptedModel(READ, gaps(open_paper.pk, embargoed.pk, draft.pk), EDIT)
    result = run(model, owner, similar)
    sent = " ".join(user for _, user in model.calls)
    assert "Open used sensors." in sent
    assert "Embargoed used sensors." not in sent and "Draft used sensors." not in sent
    assert result.report.gaps[0].seen_in == (open_paper.pk,)
