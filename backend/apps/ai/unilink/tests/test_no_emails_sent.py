"""No email address reaches a model or Voyage from matching or papers (IR-1456, IR-1454)."""

import pytest

from apps.ai.composition import CompositionRoot, use_composition_root
from apps.ai.models import MatchPair, PaperLink, UniLinkSubmission
from apps.ai.tests.corpus import make_user
from apps.ai.unilink.matching import find_matches, link_papers, similar_projects

from .builders import add_item, open_proposal, profile_of, published_paper
from .test_matching import Judge
from .test_papers import Labeller, paper
from .test_search import Embedder, Reranker

pytestmark = pytest.mark.django_db

PLAN = "We will check water levels with {}."
LEVELS = "Ask {} for our hourly water levels."
PAPER = "Water levels were kindly shared by {}."
#: What a saved reading holds: it was made from the text without addresses.
HIDDEN = "[email]"


class Embeds(Embedder):
    """Remembers stored texts as well as searches."""

    def embed_documents(self, texts):
        self.asked += texts
        return super().embed_documents(texts)


def read(kind, sentence, **subject):
    profile = profile_of(**subject)
    add_item(profile, kind, "Water levels", sentence.format(HIDDEN), ideal_offer="We record water levels.")
    return profile


@pytest.fixture
def asker():
    return make_user("asker@iris.test")


@pytest.fixture(params=["typed idea", "proposal"])
def profile(request, asker):
    text = PLAN.format("mia.reyes@iris.test")
    if request.param == "proposal":
        return read("need", PLAN, proposal=open_proposal("Floods", text, owners=[asker]))
    return read("need", PLAN, submission=UniLinkSubmission.objects.create(owner=asker, kind="text", text=text))


def sent_by(model, embedder, reranker):
    return " ".join([*(user for _, user in model.calls), *embedder.asked, *map(str, reranker.sent)])


def run(step, profile, model, asker):
    embedder, reranker = Embeds(), Reranker()
    with use_composition_root(CompositionRoot(llm=model, embedder=embedder, reranker=reranker)):
        step(profile, user=asker)
    sent = sent_by(model, embedder, reranker)
    assert HIDDEN in sent and "@" not in sent


def test_a_match_is_judged_and_quoted_without_addresses(profile, asker):
    offer = read("offer", LEVELS, proposal=open_proposal("Sensors", LEVELS.format("juan.cruz@iris.test")))
    run(find_matches, profile, Judge(Sensors="full"), asker)
    pair = MatchPair.objects.get()
    assert (pair.need_quote, pair.offer_quote) == (PLAN.format(HIDDEN), LEVELS.format(HIDDEN))
    assert offer.items.get().embeddings.exists()


def test_a_paper_is_labelled_and_quoted_without_addresses(profile, asker):
    read("open_end", PAPER, paper=published_paper("Water levels", PAPER.format("ana.lim@iris.test")))
    model = Labeller({"Water levels": ("builds_on", PAPER.format(HIDDEN))}, project_quote=PLAN.format(HIDDEN))
    run(link_papers, profile, model, asker)
    link = PaperLink.objects.get()
    assert (link.label, link.paper_quote) == ("builds_on", PAPER.format(HIDDEN))


def test_similar_projects_hold_no_address(asker):
    paper("Water levels", PAPER.format("ana.lim@iris.test"))
    embedder = Embeds()
    with use_composition_root(CompositionRoot(embedder=embedder)):
        [found] = similar_projects(asker, "Floods", PLAN.format("mia.reyes@iris.test"))
    assert found.text == PAPER.format(HIDDEN) and "@" not in " ".join(embedder.asked)
