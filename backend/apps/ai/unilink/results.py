"""What a person sees of a finished search, checked again on every read (IR-1454).

A Proposal that closed, or a paper the reader can no longer open, is left out
here even before anything stored about it is deleted (ADR-081 §8). About another
team only their own words are returned, never what the AI worked out about them
(ADR-082 §8).
"""

from __future__ import annotations

from typing import Iterable, Optional

from apps.ai.grants.reads import open_proposals, research_records
from apps.ai.models import MatchPair, MatchRun, PaperLink, ProfileItem, WorkProfile
from apps.ai.models.unilink import StepState
from apps.ai.policy import decision_for_proposal
from apps.records.models import Record
from apps.records.views_proposals import ProposalSummarySerializer

from .profiles import PAPER, allowed_as
from .quotes import find_quote
from .submissions import State
from .types import Work

Kind, Section, Direction = ProfileItem.Kind, ProfileItem.Section, MatchPair.Direction

#: ``None`` means not ready, and an empty list means nothing was found.
NOTHING_YET = {"gaps": None, "offers": None, "more": None, "matches": None, "papers": None}


def of_submission(submission, user) -> dict:
    """Everything found for ``submission``, for ``user``, its owner."""
    if submission.proposal and not decision_for_proposal(submission.proposal):
        return dict(NOTHING_YET)
    run = (
        MatchRun.objects.filter(submission=submission, state=StepState.DONE)
        .select_related("profile").order_by("-pk").first()
    )
    profile = run.profile if run else _profile_of(submission)
    if profile is None:
        return dict(NOTHING_YET)
    items = list(profile.items.all())
    links = submission.proposal.paper_links if submission.proposal else submission.paper_links
    return {
        "gaps": [_gap(item) for item in items if (item.kind, item.section) == (Kind.NEED, Section.MAIN)],
        "offers": [_offer(item) for item in items if (item.kind, item.section) == (Kind.OFFER, Section.MAIN)],
        "more": _more([item for item in items if item.section == Section.MORE], user),
        "matches": _matches(run, user) if run else None,
        "papers": _papers(links, user, with_reason=True) if submission.state == State.DONE else None,
    }


def papers_for(proposal: Record, user) -> list[dict]:
    """The papers an open Proposal could build on, for anyone who can open it."""
    if not decision_for_proposal(proposal):
        return []
    # The reason is the AI's view of the Proposal, so it is for its own team.
    theirs = proposal.owners.filter(user=user).exists()
    return _papers(proposal.paper_links.filter(label=PaperLink.Label.BUILDS_ON), user, with_reason=theirs)


def proposals_building_on(paper: Record, user) -> list[dict]:
    """Cards of the open Proposals that could continue ``paper``, newest first."""
    if allowed_as(paper) != PAPER:
        return []
    links = PaperLink.objects.filter(
        paper=paper, label=PaperLink.Label.BUILDS_ON, proposal__isnull=False).select_related("proposal")
    ids = [link.proposal_id for link in links if _still_said(link, paper)]
    return [
        {"proposal": _card(proposal)}
        for proposal in _with_card(open_proposals(user).filter(pk__in=ids))
        .order_by("-created_at", "-pk")
    ]


# -- your own ------------------------------------------------------------------


def _profile_of(submission) -> Optional[WorkProfile]:
    subject = {"proposal": submission.proposal} if submission.proposal else {"submission": submission}
    return WorkProfile.objects.filter(state=StepState.DONE, **subject).order_by("-pk").first()


def _offer(item: ProfileItem) -> dict:
    return {"id": item.pk, "type": item.type, "text": item.text, "quote": item.quote}


def _gap(item: ProfileItem) -> dict:
    return {
        **_offer(item), "plain": item.plain, "question": item.question,
        "importance": item.importance, "found_by": item.found_by,
    }


def _more(items: list[ProfileItem], user) -> list[dict]:
    wanted = {pk for item in items for pk in item.seen_in}
    # A similar project may be a paper or another open Proposal.
    titles = {
        pk: title for readable in (research_records(user), open_proposals(user)) if wanted
        for pk, title in readable.filter(pk__in=wanted).values_list("pk", "title")
    }
    return [
        {
            **_offer(item), "kind": item.kind, "question": item.question, "found_by": item.found_by,
            "seen_in": [{"id": pk, "title": titles[pk]} for pk in item.seen_in if pk in titles],
        }
        for item in items
    ]


# -- other teams ---------------------------------------------------------------


def _with_card(proposals):
    return proposals.select_related("classification").prefetch_related("authors")


def _card(proposal: Record) -> dict:
    return dict(ProposalSummarySerializer(proposal).data)


def _matches(run: MatchRun, user) -> list[dict]:
    matches = list(run.matches.prefetch_related("pairs__need", "pairs__offer"))
    still_open = _with_card(open_proposals(user)).in_bulk([match.proposal_id for match in matches])
    shown = []
    for match in matches:
        proposal = still_open.get(match.proposal_id)
        if proposal is None:
            continue
        pairs = [shown_pair for pair in match.pairs.all() if (shown_pair := _pair(pair, proposal))]
        if pairs:
            shown.append({"other_field": match.other_field, "proposal": _card(proposal), "pairs": pairs})
    return shown


def still_holds(match, proposal: Record) -> bool:
    """Whether ``proposal``, the other team's, still says something it was matched on."""
    return any(_pair(pair, proposal) for pair in match.pairs.select_related("need", "offer"))


def _text_of(record: Record) -> Work:
    """The same text that was read, so a quote with "[email]" in it still counts."""
    return Work(record.title, record.abstract or "").without_emails()


def _pair(pair: MatchPair, proposal: Record) -> Optional[dict]:
    """One need and offer, or ``None`` when the other team no longer says it."""
    they_offer = pair.direction == Direction.THEY_OFFER
    yours, theirs = (pair.need, pair.offer) if they_offer else (pair.offer, pair.need)
    your_quote, their_quote = (
        (pair.need_quote, pair.offer_quote) if they_offer else (pair.offer_quote, pair.need_quote))
    said = _text_of(proposal)
    if theirs.section != Section.MAIN or not find_quote(their_quote, said.title, said.text):
        return None
    return {
        "direction": pair.direction, "item": yours.pk, "verdict": pair.verdict,
        "your_quote": your_quote, "their_quote": their_quote,
        # Written about a need of theirs, these would say what the AI thinks they lack.
        "reason": pair.reason if they_offer else "",
        "concern": pair.concern if they_offer else "",
    }


# -- papers --------------------------------------------------------------------


def _papers(links: Iterable[PaperLink], user, *, with_reason: bool) -> list[dict]:
    links = list(links.select_related("proposal"))
    readable = (
        research_records(user).select_related("record_type", "classification").prefetch_related("authors")
        .in_bulk([link.paper_id for link in links])
    )
    return [
        {
            "label": link.label, "project_quote": link.project_quote, "paper_quote": link.paper_quote,
            "reason": link.reason if with_reason else "",
            "paper": _paper(readable[link.paper_id]),
        }
        for link in links
        if link.paper_id in readable and allowed_as(readable[link.paper_id]) == PAPER
        and _still_said(link, readable[link.paper_id])
    ]


def _still_said(link: PaperLink, paper: Record) -> bool:
    """Whether the Proposal and the paper still say what the link quotes. A typed idea never changes."""
    if link.project_quote and link.proposal:
        project = _text_of(link.proposal)
        if not find_quote(link.project_quote, project.title, project.text):
            return False
    if not link.paper_quote:
        return True
    said = _text_of(paper)
    left_open = ProfileItem.objects.filter(profile__paper=paper, kind=Kind.OPEN_END).values_list("quote", flat=True)
    return bool(find_quote(link.paper_quote, said.title, said.text, *left_open))


def _paper(paper: Record) -> dict:
    return {
        "id": paper.pk, "title": paper.title, "authors": [author.name for author in paper.authors.all()],
        "year": paper.year_accomplished or paper.year_completed or paper.publication_year,
        "abstract": paper.abstract or "",
        "classification_name": paper.classification.name if paper.classification else "",
    }
