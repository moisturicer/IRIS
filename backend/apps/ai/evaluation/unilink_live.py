"""UniLink inside its evaluation (IR-1457): the product's own code, called and never copied.

An input is handed over the way a person hands over an idea: typed text, with an owner.
UniLink then reads it, finds its gaps and matches it, exactly as a worker would. What it
may see is set by hiding every other test Record, so UniLink's own access rules do the
filtering. That is why this only runs in the evaluation's own database.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from functools import wraps
from pathlib import Path

from django.db import connection
from django.utils import timezone

from apps.ai.admission.errors import AdmissionDenied
from apps.ai.composition import composition_root, use_composition_root
from apps.ai.indexing import embed_record_summary
from apps.ai.models.embedding import RecordEmbedding, RecordSpaceEmbedding
from apps.ai.models.unilink import MatchPair, PaperLink, ProfileItem, StepState, UniLinkSubmission, WorkProfile
from apps.ai.unilink import profiles, running
from apps.ai.unilink.formats import BAD_REPLY, MODEL_UNAVAILABLE, StepFailed, denial
from apps.ai.unilink.index import index_profile
from apps.ai.unilink.judge import Asked, judge, judge_model
from apps.ai.unilink.matching import similar_projects
from apps.ai.unilink.papers import Papers, best_links, relate
from apps.ai.unilink.quotes import find_quote
from apps.ai.unilink.search import OtherTeams, Searcher
from apps.ai.unilink.service import analyse
from apps.ai.unilink.types import Relation, Work
from apps.records.models import Record

from . import unilink_database as database
from .runfile import load_json, write_json
from .unilink import FULL, KEYWORD, MEANING, MERGED, NONE, PAPER_DEPTH, RERANKED, UNILINK
from .unilink_systems import (
    Answer, Document, EvalInput, FoundGap, Offer, Suggestion, SystemUnavailable, UniLinkPlan, Verdict,
)

ASKER = "unilink-eval-asker@iris.test"
SEARCH_CHECK = "search-check"
#: Any number, the same in every run: one evaluation at a time in one database.
LOCK = 1457
Kind, Section, Direction = ProfileItem.Kind, ProfileItem.Section, MatchPair.Direction


class _Stopping:
    """A vendor whose failure ends the step.

    The product goes on by keyword without its search vendor. Scoring that would score the outage.
    """

    def __init__(self, vendor, root):
        self._vendor, self._root = vendor, root

    def __getattr__(self, name):
        found = getattr(self._vendor, name)
        if not callable(found):
            return found

        def call(*args, **kwargs):
            try:
                return found(*args, **kwargs)
            except AdmissionDenied as exc:
                raise StepFailed("search", denial(exc.reason)) from exc
            except Exception as exc:
                if not self._root.vendor_unavailable(exc):
                    raise
                raise StepFailed("search", MODEL_UNAVAILABLE) from exc
        return call


class _StoppingRoot:
    def __init__(self, root):
        self._root = root

    def __getattr__(self, name):
        return getattr(self._root, name)

    def embedder(self):
        return _Stopping(self._root.embedder(), self._root)

    def reranker(self):
        return _Stopping(self._root.reranker(), self._root)


def _stops_in_an_outage(method):
    @wraps(method)
    def wrapper(*args):
        with use_composition_root(_StoppingRoot(composition_root())):
            return method(*args)
    return wrapper


class _Keys(dict):
    """Record ids as the evaluation's keys. A Record that wasn't given gets a name of its own, so it is counted."""

    def __missing__(self, pk):
        return f"record:{pk}"


class UniLink:
    """A `System` that is also a `GapFinder`, `Judge` and `Searcher`."""

    name = UNILINK

    def __init__(self, plan: UniLinkPlan, papers: Sequence[Document], *, cache: Path, made_by: Mapping,
                 read_again: bool = False):
        """``papers`` are the ones gaps are found with. ``made_by`` says which model and code do the reading."""
        self.planned, self.planned_once = plan.planned, plan.planned_once
        name = database.database_name()
        if not database.is_evaluation_database():
            raise SystemUnavailable(f"refusing to run UniLink in {name!r}: it hides and shows whole sets of papers. "
                                    f"Use the database load_unilink_corpus filled, {database.DATABASE_PREFIX}…")
        self._marker, self._made_by = Path(cache) / f"{name}-readings.json", dict(made_by)
        kept = load_json(self._marker) if self._marker.exists() else {}
        same = kept.get("made_by") == self._made_by
        self._unread = set(kept["unread"]) if same else set()
        # Vectors too: a rehearsal's are made up, and look like the real model's.
        self._stale = not same and (WorkProfile.objects.exists() or RecordEmbedding.objects.exists())
        if self._stale and not read_again:
            raise SystemUnavailable(f"{name} holds readings made by another model or version of UniLink. Use a freshly "
                                    "loaded database, or pay to read every project again with --read-again.")
        self._papers, self._started = tuple(papers), False
        self._ids = {(title, text): pk for pk, title, text in
                     Record.objects.with_deleted().values_list("pk", "title", "abstract")}

    # ── the shared work ──

    @_stops_in_an_outage
    def prepare(self, documents: Sequence[Document]) -> dict:
        """Read each project for its offers and needs, once. Returns the ones it couldn't read."""
        for one in documents:
            pk = self._show([one])[0]
            if one.key in self._unread:
                continue  # Asking again would cost again, and could change the pool halfway.
            result = profiles.build(pk)
            if result.reason in (BAD_REPLY, profiles.TOO_LONG):
                # As in the product: a project that can't be read is never matched.
                self._unread.add(one.key)
                self._mark()
            elif result.outcome not in (profiles.Outcome.SAVED, profiles.Outcome.UNCHANGED):
                raise StepFailed("read", result.reason or result.outcome.value)
            else:
                index_profile(WorkProfile.objects.get(proposal=pk, state=StepState.DONE).pk)
        return {"unread": [one.key for one in documents if one.key in self._unread]}

    @_stops_in_an_outage
    def prepare_papers(self, documents: Sequence[Document]) -> dict:
        """Give each paper the vector IRIS gives a published paper."""
        for one in documents:
            if (one.title, one.text) not in self._ids:
                made = database.paper(one.title, one.text, database.account(database.OWNER, "Evaluation"))
                # `bulk_create` sends no save signal, so nothing else is queued.
                self._ids[one.title, one.text] = Record.objects.bulk_create([made])[0].pk
            done = embed_record_summary(self._show([one])[0], provider=composition_root().embedder(), skip_existing=True)
            if done.refused:
                raise StepFailed("index", done.reason)
        return {}

    # ── the four things it is asked for ──

    @_stops_in_an_outage
    def answer(self, item: EvalInput, pool: Sequence[Document], papers: Sequence[Document]) -> Answer:
        """A whole run for one input. With no projects to search, only the papers are looked for."""
        keys = _Keys(zip(self._show([*pool, *papers]), [d.key for d in (*pool, *papers)]))
        if not pool:
            return Answer(papers=self._closest(item, keys))
        started = timezone.now()
        asked = UniLinkSubmission.objects.create(
            owner=self._asker(), kind=UniLinkSubmission.Kind.TEXT, title=item.title, text=item.text)
        try:
            running.run(asked.pk)
            asked.refresh_from_db()
            # As in the product: if only the papers' reply is unusable, the teams found still count.
            matched = asked.reason == BAD_REPLY and asked.runs.filter(state=StepState.DONE).exists()
            if asked.state != UniLinkSubmission.State.DONE and not matched:
                raise StepFailed("run", asked.reason)
            return _answer(asked, started, keys)
        finally:
            asked.delete()

    @_stops_in_an_outage
    def find_gaps(self, item: EvalInput) -> tuple[FoundGap, ...]:
        self._show(self._papers)
        asker, work = self._asker(), Work(item.title, item.text).without_emails()
        report = analyse(asker.pk, work, similar_projects(asker, work.title, work.text)).report
        return tuple(FoundGap(gap.type.value, gap.what, gap.quote, gap.question) for gap in report.gaps)

    @_stops_in_an_outage
    def judge(self, item: EvalInput, gap: FoundGap, offers: Sequence[tuple[str, Document]]) -> list[str]:
        shown = self._show([document for _, document in offers])
        ids = [ProfileItem.objects.filter(profile__proposal=pk, kind=Kind.OFFER, section=Section.MAIN, text=what)
               .values_list("pk", flat=True)[0] for pk, (what, _) in zip(shown, offers)]
        teams = self._teams()
        rated = judge(Asked(gap.what, gap.quote, Work(item.title, item.text).without_emails()), teams.load(ids),
                      llm=judge_model(), teams=teams, allowed=_yes)
        coverage = {one.found.item_id: one.coverage.value for one in rated}
        return [coverage[pk] for pk in ids]

    @_stops_in_an_outage
    def rank(self, query: str, documents: Sequence[Document]) -> dict[str, list[str]]:
        """The documents become one test project's offers, so the search that finds offers ranks them."""
        # Each paper is one long "sentence" of the project. One of a word or two can't be quoted, so it is never found.
        said = {d.key: Work(d.title, f"{d.title}\n{d.text}".strip()).without_emails().text for d in documents}
        said = {key: text for key, text in said.items() if find_quote(text, text)}
        self._show([])
        holder = Record.objects.bulk_create([database.project(
            "Search check", "\n\n".join(said.values()), database.account(database.OWNER, "Evaluation"))])[0]
        try:
            profile = WorkProfile.objects.create(proposal=holder, text_hash=SEARCH_CHECK, state=StepState.DONE)
            items = [ProfileItem(kind=Kind.OFFER, section=Section.MAIN, type="data", text="", quote=one,
                                 found_by=ProfileItem.FoundBy.STATED) for one in said.values()]
            profiles.save_items(profile, items)
            index_profile(profile.pk)
            found = Searcher(self._teams(), allowed=_yes).offers_for(ProfileItem(text=query))
        finally:
            holder.delete()
        keys = {item.pk: key for item, key in zip(items, said)}
        return {KEYWORD: [keys[pk] for pk in found.words], MEANING: [keys[pk] for pk in found.meaning],
                MERGED: [keys[one.item_id] for one in found.merged],
                RERANKED: [keys[one.item_id] for one in found.ranked]}

    # ── the database ──

    def _start(self) -> None:
        """Once, before the first change: drop what an earlier run left half done or another model made."""
        with connection.cursor() as cursor:
            # Held until this process ends.
            cursor.execute("SELECT pg_try_advisory_lock(%s)", [LOCK])
            if not cursor.fetchone()[0]:
                raise SystemUnavailable(f"another run is using {database.database_name()}. Wait for it, or use "
                                        "another database.")
        self._started = True
        UniLinkSubmission.objects.filter(owner__email=ASKER).delete()
        WorkProfile.objects.filter(state=StepState.RUNNING).delete()
        holders = list(WorkProfile.objects.filter(text_hash=SEARCH_CHECK).values_list("proposal_id", flat=True))
        for holder in Record.objects.with_deleted().filter(pk__in=holders):
            holder.delete()
        if self._stale:
            for made in (WorkProfile, RecordEmbedding, RecordSpaceEmbedding):
                made.objects.all().delete()
        self._mark()

    def _mark(self) -> None:
        write_json(self._marker, {"made_by": self._made_by, "unread": sorted(self._unread)})

    def _show(self, documents: Sequence[Document]) -> list[int]:
        """Hide every Record but these. Returns their ids, in order."""
        if not self._started:
            self._start()
        try:
            ids = [self._ids[one.title, one.text] for one in documents]
        except KeyError:
            raise SystemUnavailable(f"{database.database_name()} doesn't hold this corpus. Load it again with "
                                    "load_unilink_corpus.") from None
        records = Record.objects.with_deleted()
        records.filter(is_deleted=False).exclude(pk__in=ids).update(is_deleted=True)
        records.filter(is_deleted=True, pk__in=ids).update(is_deleted=False)
        return ids

    def _asker(self):
        """Owns no project, so none is left out as its own."""
        return database.account(ASKER, "Asker")

    def _teams(self) -> OtherTeams:
        return OtherTeams(self._asker().pk, WorkProfile())

    def _closest(self, item: EvalInput, keys: Mapping[int, str]) -> tuple[Suggestion, ...]:
        papers, work = Papers(self._asker().pk), Work(item.title, item.text).without_emails()
        linked = relate(work, papers.closest(work, allowed=_yes), llm=judge_model(), papers=papers, allowed=_yes)
        return tuple(
            Suggestion(keys[one.paper.record_id], one.link.reason, one.link.project_quote, one.link.paper_quote,
                       builds_on=one.link.relation is Relation.BUILDS_ON)
            for one in best_links(linked, PAPER_DEPTH))


def _yes() -> bool:
    return True


# ── reading what a run saved ─────────────────────────────────────────────────

def _answer(asked: UniLinkSubmission, started, keys: Mapping[int, str]) -> Answer:
    profile, run = asked.profiles.get(), asked.runs.get()
    items = list(profile.items.all())
    main = [one for one in items if one.section == Section.MAIN]
    needs = [one for one in main if one.kind == Kind.NEED]
    place = {one.pk: number for number, one in enumerate(needs)}
    teams = [(keys[match.proposal_id], list(match.pairs.all()))
             for match in run.matches.order_by("rank").prefetch_related("pairs")]
    return Answer(
        gaps=tuple(FoundGap(one.type, one.text, one.quote, one.question) for one in needs),
        offers=tuple(Offer(one.type, one.text, one.quote) for one in main if one.kind == Kind.OFFER),
        teams=tuple(_team(key, pairs, place) for key, pairs in teams),
        papers=tuple(
            Suggestion(keys[link.paper_id], link.reason, link.project_quote, link.paper_quote,
                       builds_on=link.label == Relation.BUILDS_ON.value)
            for link in PaperLink.objects.filter(submission=asked).order_by("position")),
        verdicts=tuple(_verdicts(run.settings["verdicts"], place, keys)),
        more_to_consider=tuple(one.question or one.text for one in items
                               if one.section == Section.MORE and one.kind == Kind.NEED),
        gaps_seconds=(profile.created_at - started).total_seconds(),
        matches_seconds=(run.updated_at - started).total_seconds(),
    )


def _team(key: str, pairs: list[MatchPair], place: Mapping[int, int]) -> Suggestion:
    """The team's best offer for us, or what it needs from us if it offers nothing."""
    offers = [pair for pair in pairs if pair.direction == Direction.THEY_OFFER]
    if not offers:
        best = min(pairs, key=lambda pair: (pair.verdict != FULL, pair.pk))
        return Suggestion(key, best.reason, best.offer_quote, best.need_quote, None, best.verdict)
    best = min(offers, key=lambda pair: (pair.verdict != FULL, place[pair.need_id]))
    return Suggestion(key, best.reason, best.need_quote, best.offer_quote, place[best.need_id], best.verdict)


def _verdicts(pairs, place: Mapping[int, int], keys: Mapping[int, str]):
    """Every offer judged against one of our needs, with the verdict that stood."""
    ours = [(place[mine], theirs, said) for mine, theirs, said in pairs if mine in place]
    offers = ProfileItem.objects.select_related("profile").in_bulk([theirs for _, theirs, _ in ours])
    for gap, theirs, said in ours:
        # Asked twice, the lower one stands, and only "none" is lower than the "partial" that was doubted.
        yield Verdict(gap, keys[offers[theirs].profile.proposal_id], offers[theirs].text,
                      NONE if NONE in said else said[0])
