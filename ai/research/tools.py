"""Local research tools for one run (IR-719, ADR-049 §5, §9).

One transaction per call under the run's grant; the row policy decides
what is readable. Handles resolve only in their run, until expiry, on the
source they were read from. Keyword search only; providers stay gated.
"""

from __future__ import annotations

import asyncio
import base64
import hashlib
import json
import logging
import re
import secrets
from contextvars import ContextVar
from contextlib import asynccontextmanager
from dataclasses import dataclass, field
from datetime import date

import asyncpg

from ai.domain.answer_text import in_prose
from ai.domain.attachments import Attachment
from ai.domain.figures import Image
from ai.infrastructure import db
from ai.research import metadata
from ai.research.selection import Hit, Policy, choose, neighbour_positions, select
from ai.runs import anchor
from ai.runs.store import CURRENT_HANDOFF, CURRENT_SOURCE_TURN, RunStore

log = logging.getLogger(__name__)

APP_NAME = "iris-ai-research"
#: Mirrors Django's keyword index (`apps.ai.keyword_index.CONFIG`).
CONFIG = "english"
SEARCH_LIMIT = 20
PAGE_PASSAGES = 20
OUTLINE_CHUNKS = 2000
RECALL_LIMIT = 50
#: Passages one Manuscript may hold before a whole read is refused, not cut short (IR-733).
MANUSCRIPT_PASSAGES = 10000
#: Bytes a returned passage's handle, page and section add around its text, as an allowance.
PASSAGE_FRAME_BYTES = 200
#: Bytes a read's coverage block (spans, ranges, counts) adds, as an allowance; each listed page adds more.
READING_FRAME_BYTES = 800
PAGE_ENTRY_BYTES = 8
#: Characters of one recovered Turn's question or answer returned; a longer one is cut and says so (IR-735).
RECOVER_CHARS = 12000
#: A delivered answer's renumbered citation marker, replaced by the passage it bound.
MARKER = re.compile(r"\[(\d+)\]")
PARTIAL_HANDLE = re.compile(r"\[[^\]]*$")
#: The shortest repeat at a passage's start taken as extraction overlap rather than coincidence.
MIN_OVERLAP_CHARS = 24
#: Element kinds whose rendering is not interpreted: the text carries them, never what they show.
FORMULA, CAPTION = "formula", "caption"

#: Passages each search signal contributes before fusion; a sample size, never a relevance cut-off (IR-886).
CANDIDATES = 20
#: Records the paper-first vector read keeps before ranking their Passages.
PAPER_FIRST_RECORDS = 20
#: Papers one details call may name: an abstract is up to 10,000 characters (IR-1278).
MAX_DETAILS_PAPERS = 5
#: Offices a submitter may hint a paper needs, in the order the Publish form shows them (ADR-018).
REQUESTED_OFFICES = (("requested_itso", "ITSO"), ("requested_ierc", "IERC"), ("requested_ktto", "KTTO"))

OK, NO_MATCH, PARTIAL, UNAVAILABLE = "ok", "no_match", "partial", "unavailable"
#: A search signal that is not configured, as opposed to one that failed (IR-886).
OFF = "off"
PROVIDER_GATED = "provider_gated"
PROVIDER_FAILED = "provider_failed"
SPACE_CHANGED = "embedding_space_changed"
#: A reference fits several papers; the reader is asked, never answered for (IR-750).
AMBIGUOUS = "ambiguous"
#: A paper that can be named but has no Manuscript read: nothing to read, not nothing found (IR-731).
NO_MANUSCRIPT = "no_manuscript"
#: A Figure that cannot be opened, whatever the reason: missing, refused, replaced or broken (IR-1440).
NO_FIGURE = "figure_unavailable"
#: An image of the reader's that is not in this Conversation (IR-1444).
NO_ATTACHMENT = "image_unavailable"
FIGURES_LISTED = 60


@dataclass(frozen=True)
class Source:
    """The Manuscript revision a read came from."""

    record_id: int
    chunk_set_id: int
    extraction_hash: str

    @property
    def revision(self) -> str:
        return f"{self.chunk_set_id}:{self.extraction_hash}"


@dataclass(frozen=True)
class RecordRef:
    handle: str
    record_id: int
    title: str
    #: None for a paper with no Manuscript read yet: it can be named, not read (IR-750).
    source: Source | None
    #: Completion year, carried by a listing (IR-994) and a search (IR-1316).
    year: int | None = None
    publication_year: int | None = None
    #: The day the paper was added (IR-1316).
    added: date | None = None


@dataclass(frozen=True)
class PassageRef:
    handle: str
    record_id: int
    page: int | None
    section: str
    text: str
    source: Source
    #: Leading characters of `text` that repeat the previous passage, left out when shown (IR-733).
    overlap: int = 0
    #: Handle of the passage this one continues in the same source (IR-397).
    continues: str | None = None
    #: Added from the hit's own section for context, not retrieved (IR-1055).
    section_mate: bool = False


@dataclass(frozen=True)
class Section:
    section: str
    heading: str
    level: int
    first_page: int | None
    last_page: int | None


@dataclass(frozen=True)
class Coverage:
    returned: int = 0
    #: Unknown is None, never zero.
    total: int | None = None
    truncated: bool = False
    #: Readable Records with an active Manuscript that the call looked at.
    inspected_records: int | None = None


@dataclass(frozen=True)
class Span:
    """Passages `first`..`last`, 1-based in document order, and the pages they fall on."""

    first: int
    last: int
    first_page: int | None
    last_page: int | None


@dataclass(frozen=True)
class Reading:
    """What one read of a whole Manuscript returned, and what it did not (IR-733).

    Text is extracted text only: nothing here interprets a figure or a formula.
    """

    #: Passages in the Manuscript, all of which a complete read returns.
    passages: int
    #: The stretch this read returned; None when nothing fitted or nothing was left.
    covered: Span | None = None
    #: The stretches this read did not return, in document order.
    missing: tuple[Span, ...] = ()
    #: Pages the extraction reported; None when it did not say.
    pages: int | None = None
    #: Reported pages no passage starts on: either no text was extracted from them, or a
    #: passage starting on an earlier page runs onto them. Never claimed as either.
    pages_no_passage_starts_on: tuple[int, ...] = ()
    #: Passages carrying a formula or a caption, whose visual content is not interpreted.
    formulas: int = 0
    captions: int = 0
    #: Repeated characters left out of the returned passages.
    overlap_chars: int = 0
    #: The passage to continue after; None once the Manuscript is read to its end, or when a
    #: first read had no room for even one passage (`exceeds_room`).
    continue_after: str | None = None
    title: str = ""


@dataclass(frozen=True)
class Match:
    """One reference a reader used and the papers it names (IR-750)."""

    #: 1-based position among the call's references, names first, then ids.
    reference: int
    #: "title" or "record_id".
    kind: str
    #: exact_title, short_title, title_phrase, record_id, ambiguous, close or none.
    match: str
    records: tuple[RecordRef, ...] = ()
    #: The title tier an ambiguous reference matched at.
    basis: str | None = None


@dataclass(frozen=True)
class Count:
    """An exact metadata count over the reader's readable Records (IR-750).

    A total of the catalogue as this reader may see it, never a topic estimate.
    """

    total: int
    #: (name, value) pairs as applied, taxonomy names as the catalogue spells them.
    filters: tuple[tuple[str, object], ...] = ()
    group_by: str | None = None
    #: (value, count) per group, in value order.
    groups: tuple[tuple[object, int], ...] = ()
    #: Counted Records with no value for `group_by`.
    ungrouped: int = 0
    #: The Paper Chat Record the count was confined to, if any.
    scope_record_id: int | None = None
    #: The Records counted: provenance for rechecks, never shown to a model or reader.
    population: frozenset[int] = frozenset()
    relative_to: str = metadata.RELATIVE_TO
    #: Records a year range left out for having no such year; None with no year range (IR-1316).
    #: Not compared: a paper outside the population never makes a stated count stale.
    undated: int | None = field(default=None, compare=False)

    @property
    def figures(self) -> set[int]:
        """Every number this count computed."""
        return {self.total, self.ungrouped, *(n for _, n in self.groups)}

    @property
    def stated(self) -> set[int]:
        """Numbers that, stated in an answer, report this count: its total or a group's size."""
        return {self.total, *(n for _, n in self.groups)}


@dataclass(frozen=True)
class RecoveredTurn:
    """One original Turn of the Conversation, read again from where it is stored (IR-735).

    Its citation markers are replaced by fresh handles to the passages they
    cited, so a value quoted from it is cited from the source, never from
    a summary.
    """

    ordinal: int
    question: str
    answer: str
    kind: str
    #: The question or answer was longer than RECOVER_CHARS.
    truncated: bool = False


@dataclass(frozen=True)
class FigureRef:
    """One Figure of the paper's current source (IR-1440)."""

    figure_id: int
    page: int
    #: As printed; empty when it has none.
    caption: str
    source: Source


@dataclass(frozen=True)
class PaperDetails:
    """What the Publish form recorded for one readable Record, plus its IP kinds (IR-1278, IR-1356).

    Entered by the submitter, never read from the Manuscript. None is not recorded.
    """

    handle: str
    record_id: int
    title: str
    #: Names in the order they were entered.
    authors: tuple[str, ...] = ()
    #: The Adviser's full name, or the name kept for a deleted one; never an email.
    adviser: str | None = None
    year_completed: int | None = None
    year_accomplished: int | None = None
    publication_year: int | None = None
    record_type: str | None = None
    classification: str | None = None
    psced: str | None = None
    keywords: tuple[str, ...] = ()
    abstract: str = ""
    origin: str | None = None
    is_ip: bool = False
    #: The public IP label: kinds whose IP document ITSO marked Filed or Approved (IR-1356).
    ip_kinds: tuple[str, ...] = ()
    for_commercialization: bool = False
    community_extension: bool = False
    requires_ethics_review: bool = False
    #: Offices the submitter hinted the paper needs (ADR-018).
    requested_offices: tuple[str, ...] = ()
    #: The day the paper was added to IRIS (IR-1316).
    date_added: date | None = None

    @property
    def completion_year(self) -> int | None:
        return self.year_accomplished if self.year_accomplished is not None else self.year_completed

    @property
    def years(self) -> set[int]:
        return {y for y in (self.year_completed, self.year_accomplished, self.publication_year) if y is not None}


@dataclass(frozen=True)
class ToolResult:
    status: str
    reason: str | None = None
    records: tuple[RecordRef, ...] = ()
    matches: tuple[Match, ...] = ()
    count: Count | None = None
    passages: tuple[PassageRef, ...] = ()
    sections: tuple[Section, ...] = ()
    reading: Reading | None = None
    turn: RecoveredTurn | None = None
    coverage: Coverage = field(default_factory=Coverage)
    dependencies: frozenset[Source] = frozenset()
    #: Provider calls the tool would make; none runs here.
    provider_operations: tuple[str, ...] = ()
    #: (signal, "ok" or why not) for each part of a combined search (IR-886).
    signals: tuple[tuple[str, str], ...] = ()
    #: Recorded details of the papers a details call could read (IR-1278).
    details: tuple[PaperDetails, ...] = ()
    #: Papers a search's year range left out for having no such year (IR-1316).
    undated: int | None = None
    #: Figures a list found, or the one opened (IR-1440).
    figures: tuple[FigureRef, ...] = ()
    image: Image | Attachment | None = None

    @classmethod
    def unavailable(cls, reason: str, **kw) -> "ToolResult":
        return cls(UNAVAILABLE, reason, **kw)


def _headings(title: str, path) -> list[str]:
    return [part for part in path or () if part != title]


def section_id(path: tuple[str, ...]) -> str:
    """Django's `read_papers` section id, so outlines agree across runtimes."""
    key = "\x1f".join(part.casefold() for part in path)
    return "S" + hashlib.sha256(key.encode()).hexdigest()[:8]


def _is_int(value) -> bool:
    return type(value) is int


def _day(value) -> date | None:
    """`value` as a day when it is exactly YYYY-MM-DD, else None (IR-1316)."""
    try:
        day = date.fromisoformat(value) if isinstance(value, str) else None
    except ValueError:
        return None
    return day if day is not None and day.isoformat() == value else None


def valid_filters(filters) -> bool:
    """Metadata filters as `count` and `hybrid_search` both accept them (IR-750, IR-886)."""
    return (isinstance(filters, dict) and not set(filters) - set(metadata.FILTERS)
            and all(isinstance(filters[n], str) and filters[n].strip()
                    for n in metadata.TAXONOMIES if n in filters)
            and all(_is_int(filters[n]) and metadata.YEAR_RANGE[0] <= filters[n] <= metadata.YEAR_RANGE[1]
                    for n in metadata.YEARS if n in filters)
            and all(_day(filters[n]) is not None for n in metadata.DAYS if n in filters)
            and ("is_ip" not in filters or type(filters["is_ip"]) is bool))


#: The one completion year: what the Publish form records, else an import's (IR-1316).
COMPLETION_YEAR = "coalesce(r.year_accomplished, r.year_completed)"
#: The day a paper was added, in campus time (IR-1316).
DATE_ADDED = "(r.created_at AT TIME ZONE 'Asia/Manila')::date"
_DATES = f"{COMPLETION_YEAR} AS year, r.publication_year, {DATE_ADDED} AS added"
#: `list_records` orders; a date sorts newest first, unrecorded last (IR-1316).
_ORDERS = {
    "title": "",
    "completed": f"{COMPLETION_YEAR} DESC NULLS LAST, ",
    "published": "r.publication_year DESC NULLS LAST, ",
    "added": f"{DATE_ADDED} DESC, ",
}
#: How many parameters `_filter_sql` reads.
FILTER_PARAMS = 10


def _filter_sql(first: int) -> str:
    """Conditions on Record `r` for the FILTER_PARAMS parameters starting at `$first`."""
    n = range(first, first + FILTER_PARAMS)
    return (f" AND (${n[0]}::bigint IS NULL OR r.classification_id = ${n[0]})"
            f" AND (${n[1]}::bigint IS NULL OR r.psced_id = ${n[1]})"
            f" AND (${n[2]}::bigint IS NULL OR r.record_type_id = ${n[2]})"
            f" AND (${n[3]}::int IS NULL OR {COMPLETION_YEAR} >= ${n[3]})"
            f" AND (${n[4]}::int IS NULL OR {COMPLETION_YEAR} <= ${n[4]})"
            f" AND (${n[5]}::boolean IS NULL OR r.is_ip = ${n[5]})"
            f" AND (${n[6]}::int IS NULL OR r.publication_year >= ${n[6]})"
            f" AND (${n[7]}::int IS NULL OR r.publication_year <= ${n[7]})"
            f" AND (${n[8]}::date IS NULL OR {DATE_ADDED} >= ${n[8]})"
            f" AND (${n[9]}::date IS NULL OR {DATE_ADDED} <= ${n[9]})")


_COLUMNS = ("c.id, c.record_id, c.chunk_set_id, cs.extraction_hash, c.source_page,"
            " c.content, c.context_path, r.title, c.sequence, c.token_count, c.section_key")
_CHUNKS = ("FROM iris_ai.research_chunks() c"
           " JOIN iris_ai.research_chunksets() cs ON cs.id = c.chunk_set_id AND cs.is_active"
           " JOIN public.records_record r ON r.id = c.record_id")
#: $1 query, $2 scope, $3 limit, $4.. filters.
KEYWORD_SQL = (
    f"""WITH q AS (SELECT replace(plainto_tsquery('{CONFIG}', $1)::text, '&', '|')::tsquery AS q)
        SELECT {_COLUMNS}, count(*) OVER () AS total {_CHUNKS}, q
         WHERE c.deleted_at IS NULL AND c.search_vector @@ q.q
           AND ($2::bigint IS NULL OR c.record_id = $2)""" + _filter_sql(4)
    + " ORDER BY ts_rank(c.search_vector, q.q) DESC, c.id LIMIT $3")
# Both vector reads order the policy-filtered rows of a set-returning function, so they are exact
# scans and no HNSW index (nor its ef_search depth) applies; EXPLAIN proves it in the IR-886 tests.
#: $1 space, $2 scope, $3 query vector, $4 limit, $5 papers kept, $6.. filters.
PAPER_FIRST_SQL = (
    """WITH papers AS (
            SELECT rv.record_id FROM iris_ai.research_record_vectors($1) rv
              JOIN public.records_record r ON r.id = rv.record_id
             WHERE ($2::bigint IS NULL OR rv.record_id = $2)""" + _filter_sql(6)
    + f""" ORDER BY rv.embedding OPERATOR(public.<=>) $3::public.vector, rv.record_id LIMIT $5)
        SELECT {_COLUMNS} {_CHUNKS}
          JOIN iris_ai.research_vectors($1) v ON v.chunk_id = c.id
          JOIN papers p ON p.record_id = c.record_id
         WHERE c.deleted_at IS NULL
         ORDER BY v.embedding OPERATOR(public.<=>) $3::public.vector, c.id LIMIT $4""")
#: $1 space, $2 scope, $3 query vector, $4 limit, $5.. filters.
FLAT_SQL = (
    f"""SELECT {_COLUMNS} {_CHUNKS}
          JOIN iris_ai.research_vectors($1) v ON v.chunk_id = c.id
         WHERE c.deleted_at IS NULL AND ($2::bigint IS NULL OR c.record_id = $2)""" + _filter_sql(5)
    + " ORDER BY v.embedding OPERATOR(public.<=>) $3::public.vector, c.id LIMIT $4")


def fuse_by_rank(lists, key) -> list:
    """Interleave ranked lists by position, keeping each item's best rank.

    Ports Django's `apps.ai.retrieval.fusion.fuse_by_rank`: no weight or threshold.
    """
    ranked = [list(items) for items in lists]
    seen, merged = set(), []
    for position in range(max((len(items) for items in ranked), default=0)):
        for items in ranked:
            if position < len(items) and key(items[position]) not in seen:
                seen.add(key(items[position]))
                merged.append(items[position])
    return merged


def overlap(previous: str, text: str) -> int:
    """Characters at the start of `text` that repeat the end of `previous`.

    Only a repeat of at least MIN_OVERLAP_CHARS counts, so a shared word is never dropped.
    """
    if len(text) < MIN_OVERLAP_CHARS:
        return 0
    probe = text[:MIN_OVERLAP_CHARS]
    start = previous.find(probe, max(0, len(previous) - len(text)))
    while start != -1:
        if text.startswith(previous[start:]):
            return len(previous) - start
        start = previous.find(probe, start + 1)
    return 0


#: Characters per token, for a chunk with no stored count.
CHARS_PER_TOKEN = 4


def _retrieved(passages) -> int:
    """Passages search found; section context is not a match."""
    return sum(not p.section_mate for p in passages)


def _hit(row) -> Hit:
    """A row as selection sees it."""
    key = row["section_key"]
    if isinstance(key, str):
        key = json.loads(key)
    tokens = row["token_count"]
    return Hit(row["id"], row["record_id"], row["chunk_set_id"], row["sequence"],
               tuple(key) if key else None, tokens if tokens is not None else len(row["content"]) // CHARS_PER_TOKEN + 1)


def shown_bytes(text: str) -> int:
    """What `text` costs once JSON-encoded in a tool result and again as message content."""
    return len(json.dumps(json.dumps(text, ensure_ascii=False), ensure_ascii=False).encode("utf-8"))


#: $1 Record ids. Every table here is read under the row policy; the Adviser's name only
#: through `research_advisers`, which answers for Records this grant may read (IR-1278).
DETAILS_SQL = f"""
    SELECT r.id, r.title, r.year_completed, r.year_accomplished, r.publication_year, r.abstract,
           r.keywords, r.origin, r.is_ip, r.ip_kinds, r.for_commercialization, r.community_extension,
           r.requires_ethics_review, r.requested_itso, r.requested_ierc, r.requested_ktto,
           {DATE_ADDED} AS date_added,
           c.name AS classification, p.name AS psced, t.name AS record_type,
           ARRAY(SELECT a.name FROM public.records_author a WHERE a.record_id = r.id ORDER BY a.id) AS authors,
           adv.name AS adviser
      FROM public.records_record r
      LEFT JOIN public.records_classification c ON c.id = r.classification_id
      LEFT JOIN public.records_pscedclassification p ON p.id = r.psced_id
      LEFT JOIN public.records_recordtype t ON t.id = r.record_type_id
      LEFT JOIN iris_authz.research_advisers($1::bigint[]) adv ON adv.record_id = r.id
     WHERE r.id = ANY($1::bigint[])"""


def _paper_details_from_row(handle: str, row) -> PaperDetails:
    keywords = row["keywords"]
    return PaperDetails(
        handle=handle, record_id=row["id"], title=row["title"],
        authors=tuple(name for name in row["authors"] if name and name.strip()),
        adviser=row["adviser"] or None,
        year_completed=row["year_completed"], year_accomplished=row["year_accomplished"],
        publication_year=row["publication_year"],
        record_type=row["record_type"], classification=row["classification"], psced=row["psced"],
        keywords=tuple(k for k in keywords if isinstance(k, str) and k.strip()) if isinstance(keywords, list) else (),
        abstract=row["abstract"] or "", origin=row["origin"] or None,
        is_ip=row["is_ip"], ip_kinds=tuple(row["ip_kinds"] or ()),
        for_commercialization=row["for_commercialization"], community_extension=row["community_extension"],
        requires_ethics_review=row["requires_ethics_review"],
        requested_offices=tuple(office for column, office in REQUESTED_OFFICES if row[column]),
        date_added=row["date_added"],
    )


def _dates(row) -> dict:
    """A row's three dates as `RecordRef` fields; none when the paper was not read (IR-1316)."""
    return {} if row is None else {
        "year": row["year"], "publication_year": row["publication_year"], "added": row["added"]}


def _span(rows, first: int, last: int) -> Span:
    """Rows `first`..`last` (0-based, inclusive) as a 1-based Span."""
    pages = [r["source_page"] for r in rows[first:last + 1] if r["source_page"] is not None]
    return Span(first + 1, last + 1, min(pages, default=None), max(pages, default=None))


def _journalled(reading: Reading) -> dict:
    """A read's coverage as numbers only, for the run journal."""
    covered = reading.covered
    return {
        "passages": reading.passages, "covered": [covered.first, covered.last] if covered else None,
        "missing": [[m.first, m.last] for m in reading.missing], "pages": reading.pages,
        "pages_no_passage_starts_on": len(reading.pages_no_passage_starts_on), "formulas": reading.formulas,
        "captions": reading.captions, "overlap_chars": reading.overlap_chars,
    }


class _Refused(Exception):
    def __init__(self, reason: str):
        super().__init__(reason)
        self.reason = reason


#: Inside a concurrent tool group, set when every earlier call has committed (IR-1003).
#: A call waits on it before writing its journal entry, so entries keep call order.
EARLIER_COMMITTED: ContextVar = ContextVar("research_earlier_committed", default=None)


class ResearchTools:
    def __init__(self, dsn: str, grant: str | None, run_id, fence: int,
                 scope_record_id: int | None = None, *, embedding_provider=None, embedding_ledger=None,
                 reranker=None, follow_stored_grant: bool = False,
                 cache_query_vectors: bool = False, selection: Policy | None = None,
                 figures=None):
        self.dsn = dsn
        #: Django's Figure route; None opens no Figure (IR-1440).
        self.figures = figures
        self.grant = grant
        self.run_id = run_id
        self.fence = fence
        self.scope = scope_record_id
        self.embedding_provider = embedding_provider
        self.embedding_ledger = embedding_ledger
        #: Off when None (IR-886); admitted through `embedding_ledger`.
        self.reranker = reranker
        #: The Embedding Space this run's first semantic search read; a later one must match (IR-886).
        self.space_id: int | None = None
        # A worker's tools read under the grant the run holds *now*, so a reader's
        # reconnect reaches a run already in progress (IR-880). Off, `grant` is the authority.
        self.follow_stored_grant = follow_stored_grant
        #: (space id, query) -> vector, for this run alone; never shared (IR-953).
        self.cache_query_vectors = cache_query_vectors
        self._vectors: dict = {}
        #: Per-paper cap, joining and token budget (IR-397); on by default.
        self.selection = selection or Policy()

    async def _grant(self, conn) -> str | None:
        """The grant this call reads under: the run's stored one when following it (IR-880).

        Read inside the call's own short transaction, so no connection is kept across
        model inference. Only `RunStore.status` writes it, and only a grant of exactly the
        Conversation's scope; `_session` checks that scope and the reader again.
        """
        if not self.follow_stored_grant:
            return self.grant
        run = await conn.fetchrow(
            "SELECT state, fence, reader_grant FROM iris_ai.ask_run WHERE id = $1", self.run_id)
        if run is None or run["state"] != "running" or run["fence"] != self.fence:
            raise _Refused("run_ended")
        return run["reader_grant"]

    @asynccontextmanager
    async def _session(self):
        async with db.connection(self.dsn, APP_NAME) as conn:
            async with conn.transaction():
                grant = await self._grant(conn)
                if not grant:
                    raise _Refused("unauthorized")
                try:
                    claims = await conn.fetchval(
                        "SELECT iris_authz.begin_research($1, 'reader_session')", grant)
                except asyncpg.InsufficientPrivilegeError:
                    raise _Refused("unauthorized") from None
                if self.follow_stored_grant:
                    # A renewal never widens the run: its scope is the claim's, exactly.
                    held = claims.get("rec")
                    if (int(held) if held is not None else None) != self.scope:
                        raise _Refused("unauthorized")
                # Held to commit, so Stop or deletion cannot interleave.
                run = await conn.fetchrow(
                    "SELECT state, fence, reader_id FROM iris_ai.ask_run WHERE id = $1 FOR SHARE",
                    self.run_id)
                if (run is None or run["state"] != "running" or run["fence"] != self.fence
                        or run["reader_id"] != int(claims["sub"])):
                    raise _Refused("run_ended")
                yield conn

    async def recheck_selection(self, selection):
        """What this run's grant finds about `selection` now, or None if its paper may not be read (IR-581).

        Read under the grant the run reads with today, so visibility, the
        disclosure gate and a Paper Chat scope are exactly the tools'.
        """
        try:
            async with self._session() as conn:
                return await anchor.assess(conn, selection)
        except _Refused:
            return None

    async def _call(self, name: str, body) -> ToolResult:
        try:
            async with self._session() as conn:
                result = await body(conn)
                coverage = result.coverage
                earlier = EARLIER_COMMITTED.get()
                if earlier is not None:
                    await earlier.wait()
                await RunStore._journal(conn, self.run_id, "tool", {
                    "tool": name, "status": result.status, "returned": coverage.returned,
                    "total": coverage.total, "truncated": coverage.truncated,
                    "inspected_records": coverage.inspected_records,
                    "sources": sorted(d.revision for d in result.dependencies),
                    **({"reading": _journalled(result.reading)} if result.reading else {}),
                })
                return result
        except _Refused as refused:
            return ToolResult.unavailable(refused.reason)

    async def _handles(self, conn, rows) -> list[str]:
        """Issue one handle per (prefix, record, chunk set, chunk), expiring with the run."""
        handles = [prefix + secrets.token_hex(10) for prefix, *_ in rows]
        await conn.executemany(
            """INSERT INTO iris_ai.research_handle
                   (handle, run_id, record_id, chunk_set_id, chunk_id, expires_at)
               SELECT $1, id, $3, $4, $5, deadline_at FROM iris_ai.ask_run WHERE id = $2""",
            [(h, self.run_id, record, chunk_set, chunk)
             for h, (_, record, chunk_set, chunk) in zip(handles, rows)],
        )
        return handles

    async def _resolve(self, conn, handle, kind: str):
        """(title, Source or None, chunk id) for a live handle of this run, or raise _Refused.

        The Source is None for a paper with no Manuscript read, which has nothing to read.
        """
        if not isinstance(handle, str) or not handle.startswith(kind):
            raise _Refused("unknown_handle")
        bound = await conn.fetchrow(
            """SELECT record_id, chunk_set_id, chunk_id FROM iris_ai.research_handle
                WHERE handle = $1 AND run_id = $2 AND expires_at > now()""",
            handle, self.run_id,
        )
        if bound is None:
            raise _Refused("unknown_handle")
        current = await conn.fetchrow(
            """SELECT r.title, cs.id AS chunk_set_id, cs.extraction_hash
                 FROM public.records_record r
                 LEFT JOIN iris_ai.research_chunksets() cs ON cs.record_id = r.id AND cs.is_active
                WHERE r.id = $1 AND ($2::bigint IS NULL OR r.id = $2)""",
            bound["record_id"], self.scope,
        )
        # Unreadable now is indistinguishable from never issued.
        if current is None:
            raise _Refused("unknown_handle")
        if current["chunk_set_id"] != bound["chunk_set_id"]:
            raise _Refused("source_replaced")
        if current["chunk_set_id"] is None:
            return current["title"], None, None
        source = Source(bound["record_id"], current["chunk_set_id"], current["extraction_hash"])
        return current["title"], source, bound["chunk_id"]

    def _passages(self, title, rows, handles, source=None, overlaps=None, placed=None):
        handle_of = {row["id"]: h for row, h in zip(rows, handles)} if placed else {}
        return tuple(
            PassageRef(
                handle=h, record_id=row["record_id"], page=row["source_page"],
                section=" > ".join(_headings(title or row["title"], row["context_path"])),
                text=row["content"],
                source=source or Source(row["record_id"], row["chunk_set_id"], row["extraction_hash"]),
                overlap=overlaps[n] if overlaps else 0,
                continues=handle_of.get(placed[n].continues) if placed else None,
                section_mate=placed[n].section_mate if placed else False,
            )
            for n, (row, h) in enumerate(zip(rows, handles))
        )

    async def _chosen(self, conn, rows, limit: int):
        """Rows as selection orders them, with each continued part's repeated text measured."""
        hits, scoped = [_hit(r) for r in rows], self.scope is not None
        neighbours = []
        if self.selection.section_mates:
            positions = neighbour_positions(choose(hits, limit, self.selection, scoped=scoped))
            neighbours = await conn.fetch(
                # Read under the grant like every search row: an unreadable mate is never added.
                f"""SELECT {_COLUMNS} {_CHUNKS}
                      JOIN unnest($1::bigint[], $2::int[]) AS p(set_id, seq)
                        ON c.chunk_set_id = p.set_id AND c.sequence = p.seq
                     WHERE c.deleted_at IS NULL AND ($3::bigint IS NULL OR c.record_id = $3)""",
                [s for s, _ in positions], [q for _, q in positions], self.scope,
            ) if positions else []
        by_id = {r["id"]: r for r in (*rows, *neighbours)}
        placed = select(hits, limit, self.selection, scoped=scoped, neighbours=[_hit(r) for r in neighbours])
        chosen = [by_id[p.hit.id] for p in placed]
        overlaps = [overlap(by_id[p.continues]["content"], by_id[p.hit.id]["content"]) if p.continues else 0
                    for p in placed]
        return chosen, placed, overlaps

    async def _found(self, conn, rows, limit: int):
        """Records and passages for a search's ranked rows, after selection."""
        rows, placed, overlaps = await self._chosen(conn, rows, limit)
        firsts = list({row["record_id"]: row for row in rows}.values())
        record_handles = await self._handles(
            conn, [("R", r["record_id"], r["chunk_set_id"], None) for r in firsts])
        passage_handles = await self._handles(
            conn, [("P", r["record_id"], r["chunk_set_id"], r["id"]) for r in rows])
        passages = self._passages(None, rows, passage_handles, overlaps=overlaps, placed=placed)
        dates = {row["id"]: row for row in await conn.fetch(
            f"SELECT r.id, {_DATES} FROM public.records_record r WHERE r.id = ANY($1::bigint[])",
            [r["record_id"] for r in firsts])}
        records = tuple(
            RecordRef(h, r["record_id"], r["title"],
                      Source(r["record_id"], r["chunk_set_id"], r["extraction_hash"]),
                      **_dates(dates.get(r["record_id"])))
            for r, h in zip(firsts, record_handles))
        return records, passages

    async def search(self, query: str, limit: int = 10) -> ToolResult:
        """Keyword search over readable Passages, ranked as Django's full-text retriever does."""
        if not _is_int(limit):
            return ToolResult.unavailable("invalid_argument")
        limit = max(1, min(limit, SEARCH_LIMIT))

        async def body(conn):
            inspected = await conn.fetchval(
                """SELECT count(DISTINCT cs.record_id) FROM iris_ai.research_chunksets() cs
                     JOIN public.records_record r ON r.id = cs.record_id
                    WHERE cs.is_active AND ($1::bigint IS NULL OR cs.record_id = $1)""",
                self.scope,
            )
            if not (query or "").strip():
                return ToolResult(NO_MATCH, coverage=Coverage(inspected_records=inspected))
            rows = await conn.fetch(
                # Any query term matches, as Django intends; `rank > 0` alone admits
                # non-matching rows, which ts_rank scores 1e-20.
                f"""WITH q AS (SELECT replace(plainto_tsquery('{CONFIG}', $1)::text, '&', '|')::tsquery AS q),
                    hits AS (
                        SELECT {_COLUMNS}, ts_rank(c.search_vector, q.q) AS rank {_CHUNKS}, q
                         WHERE c.deleted_at IS NULL AND c.search_vector @@ q.q
                           AND ($2::bigint IS NULL OR c.record_id = $2))
                    SELECT *, count(*) OVER () AS total FROM hits
                     ORDER BY rank DESC, id LIMIT $3""",
                # Room below the limit, so a capped paper's slots go to the next ranks.
                query, self.scope, max(limit, CANDIDATES),
            )
            if not rows:
                return ToolResult(NO_MATCH, coverage=Coverage(total=0, inspected_records=inspected))
            records, passages = await self._found(conn, rows, limit)
            total = rows[0]["total"]
            hits = _retrieved(passages)
            return ToolResult(
                OK, records=records, passages=passages,
                coverage=Coverage(hits, total, total > hits, inspected),
                dependencies=frozenset(p.source for p in passages),
            )

        return await self._call("search", body)

    async def open_passage(self, handle: str) -> ToolResult:
        async def body(conn):
            title, source, chunk_id = await self._resolve(conn, handle, "P")
            row = await conn.fetchrow(
                """SELECT record_id, source_page, content, context_path FROM iris_ai.research_chunks()
                    WHERE id = $1 AND chunk_set_id = $2 AND deleted_at IS NULL""",
                chunk_id, source.chunk_set_id,
            )
            if row is None:
                raise _Refused("source_replaced")
            passages = self._passages(title, [row], [handle], source)
            return ToolResult(OK, passages=passages, coverage=Coverage(1, 1),
                              dependencies=frozenset({source}))

        return await self._call_on_handle("open_passage", body)

    async def read_page(self, record_handle: str, page: int) -> ToolResult:
        if not _is_int(page):
            return ToolResult.unavailable("invalid_argument")

        async def body(conn):
            title, source, _ = await self._resolve(conn, record_handle, "R")
            # Named but never read: absent, not a page with no match (IR-731).
            if source is None:
                return ToolResult(NO_MATCH, NO_MANUSCRIPT, coverage=Coverage(total=0))
            rows = await conn.fetch(
                """SELECT id, record_id, source_page, content, context_path,
                          count(*) OVER () AS total
                     FROM iris_ai.research_chunks()
                    WHERE chunk_set_id = $1 AND source_page = $2 AND deleted_at IS NULL
                    ORDER BY sequence LIMIT $3""",
                source.chunk_set_id, page, PAGE_PASSAGES,
            )
            if not rows:
                return ToolResult(NO_MATCH, coverage=Coverage(total=0),
                                  dependencies=frozenset({source}))
            handles = await self._handles(
                conn, [("P", source.record_id, source.chunk_set_id, r["id"]) for r in rows])
            total = rows[0]["total"]
            return ToolResult(
                PARTIAL if total > len(rows) else OK,
                passages=self._passages(title, rows, handles, source),
                coverage=Coverage(len(rows), total, total > len(rows)),
                dependencies=frozenset({source}),
            )

        return await self._call_on_handle("read_page", body)

    async def outline(self, record_handle: str) -> ToolResult:
        async def body(conn):
            title, source, _ = await self._resolve(conn, record_handle, "R")
            if source is None:
                return ToolResult(NO_MATCH, NO_MANUSCRIPT)
            rows = await conn.fetch(
                """SELECT source_page, context_path FROM iris_ai.research_chunks()
                    WHERE chunk_set_id = $1 AND deleted_at IS NULL ORDER BY sequence LIMIT $2""",
                source.chunk_set_id, OUTLINE_CHUNKS + 1,
            )
            truncated = len(rows) > OUTLINE_CHUNKS
            sections: dict[str, dict] = {}
            for row in rows[:OUTLINE_CHUNKS]:
                path = _headings(title, row["context_path"])
                for level in range(1, len(path) + 1):
                    entry = sections.setdefault(section_id(tuple(path[:level])), {
                        "heading": path[level - 1], "level": level,
                        "first_page": row["source_page"], "last_page": row["source_page"],
                    })
                    entry["last_page"] = row["source_page"]
            found = tuple(Section(ident, **entry) for ident, entry in sections.items())
            status = PARTIAL if truncated else (OK if found else NO_MATCH)
            return ToolResult(status, sections=found,
                              coverage=Coverage(len(found), None if truncated else len(found), truncated),
                              dependencies=frozenset({source}))

        return await self._call_on_handle("outline", body)

    async def read_manuscript(self, record_handle: str, after: str | None = None, *,
                              max_bytes: int) -> ToolResult:
        """A paper's active Manuscript in document order, as much as `max_bytes` holds (IR-733).

        Starts at the beginning, or just after `after`, a passage handle an earlier
        read returned from the same Manuscript revision. Text repeated from the
        previous passage is left out of what is shown, never out of the passage a
        citation binds. What did not fit is reported as missing, never clipped.
        """
        if not _is_int(max_bytes) or max_bytes < 1 or (after is not None and not isinstance(after, str)):
            return ToolResult.unavailable("invalid_argument")

        async def body(conn):
            title, source, _ = await self._resolve(conn, record_handle, "R")
            if source is None:
                return ToolResult(NO_MATCH, coverage=Coverage(total=0))
            cursor = None
            if after is not None:
                _, from_source, cursor = await self._resolve(conn, after, "P")
                # A continuation reads on only in the Manuscript revision it came from.
                if from_source != source:
                    raise _Refused("foreign_continuation")
            rows = await conn.fetch(
                """SELECT id, record_id, source_page, content, context_path, element_kinds
                     FROM iris_ai.research_manuscript($1) ORDER BY sequence, id LIMIT $2""",
                source.chunk_set_id, MANUSCRIPT_PASSAGES + 1,
            )
            if len(rows) > MANUSCRIPT_PASSAGES:
                raise _Refused("manuscript_too_long")
            if not rows:
                return ToolResult(NO_MATCH, coverage=Coverage(total=0), dependencies=frozenset({source}))
            start = 0
            if cursor is not None:
                start = next((n + 1 for n, row in enumerate(rows) if row["id"] == cursor), None)
                if start is None:
                    raise _Refused("source_replaced")
            pages = await conn.fetchval("SELECT iris_ai.research_manuscript_pages($1)", source.chunk_set_id)
            starts = {r["source_page"] for r in rows}
            unstarted = tuple(p for p in range(1, (pages or 0) + 1) if p not in starts)
            repeats = [0, *(overlap(a["content"], b["content"]) for a, b in zip(rows, rows[1:]))]
            end, used = start, READING_FRAME_BYTES + PAGE_ENTRY_BYTES * len(unstarted)
            while end < len(rows):
                cost = shown_bytes(rows[end]["content"][repeats[end]:]) + PASSAGE_FRAME_BYTES
                if used + cost > max_bytes:
                    break
                used += cost
                end += 1
            chosen = rows[start:end]
            handles = await self._handles(
                conn, [("P", source.record_id, source.chunk_set_id, r["id"]) for r in chosen])
            passages = self._passages(title, chosen, handles, source, repeats[start:end])
            kinds = [set(r["element_kinds"] or ()) for r in rows]
            remaining = end < len(rows)
            reading = Reading(
                passages=len(rows), covered=_span(rows, start, end - 1) if chosen else None,
                missing=tuple(_span(rows, a, b) for a, b in ((0, start - 1), (end, len(rows) - 1)) if a <= b),
                pages=pages,
                pages_no_passage_starts_on=unstarted,
                formulas=sum(FORMULA in k for k in kinds), captions=sum(CAPTION in k for k in kinds),
                overlap_chars=sum(p.overlap for p in passages),
                continue_after=(handles[-1] if chosen else after) if remaining else None, title=title,
            )
            return ToolResult(
                PARTIAL if remaining else OK, reason="exceeds_room" if remaining and not chosen else None,
                passages=passages, reading=reading,
                coverage=Coverage(len(chosen), len(rows), remaining),
                dependencies=frozenset({source}),
            )

        return await self._call_on_handle("read_manuscript", body)

    async def resolve(self, references=(), record_ids=()) -> ToolResult:
        """Papers the reader named, by title or Record id, as fresh paper handles (IR-750).

        Several title matches are an ambiguity, never a silent choice. A Record the
        reader may not read is the same `none` as one that does not exist.
        """
        if (not isinstance(references, (list, tuple)) or not isinstance(record_ids, (list, tuple))
                or not all(isinstance(r, str) for r in references)
                or not all(_is_int(i) for i in record_ids)
                or not 0 < len(references) + len(record_ids) <= metadata.MAX_REFERENCES):
            return ToolResult.unavailable("invalid_argument")

        async def body(conn):
            rows = await conn.fetch(
                """SELECT r.id AS record_id, r.title, cs.id AS chunk_set_id, cs.extraction_hash
                     FROM public.records_record r
                     LEFT JOIN iris_ai.research_chunksets() cs ON cs.record_id = r.id AND cs.is_active
                    WHERE ($1::bigint IS NULL OR r.id = $1)
                    ORDER BY r.title, r.id""",
                self.scope,
            )
            by_id = {row["record_id"]: row for row in rows}
            found: list[tuple[str, str, list, str | None]] = []
            truncated = False
            for reference in references:
                basis, named = metadata.title_matches(rows, reference)
                truncated = truncated or len(named) > metadata.MAX_CANDIDATES
                if basis == "close_title":
                    # Nearest titles to choose from, never a silent pick (IR-995).
                    found.append(("title", "close", named[:metadata.MAX_CANDIDATES], basis))
                elif len(named) > 1:
                    found.append(("title", "ambiguous", named[:metadata.MAX_CANDIDATES], basis))
                else:
                    found.append(("title", basis, named, None))
            for record_id in record_ids:
                row = by_id.get(record_id)
                found.append(("record_id", "record_id", [row], None) if row
                             else ("record_id", "none", [], None))
            named = list({row["record_id"]: row for *_, chosen, _ in found for row in chosen}.values())
            handles = dict(zip(
                (row["record_id"] for row in named),
                await self._handles(conn, [("R", r["record_id"], r["chunk_set_id"], None) for r in named]),
            ))
            refs = {
                row["record_id"]: RecordRef(
                    handles[row["record_id"]], row["record_id"], row["title"],
                    Source(row["record_id"], row["chunk_set_id"], row["extraction_hash"])
                    if row["chunk_set_id"] is not None else None)
                for row in named
            }
            matches = tuple(
                Match(n, kind, match, tuple(refs[row["record_id"]] for row in chosen), basis)
                for n, (kind, match, chosen, basis) in enumerate(found, start=1)
            )
            resolved = sum(1 for m in matches if m.match not in ("ambiguous", "none"))
            if any(m.match == "ambiguous" for m in matches):
                status = AMBIGUOUS
            elif resolved == len(matches):
                status = OK
            else:
                status = PARTIAL if resolved else NO_MATCH
            return ToolResult(
                status, records=tuple(refs.values()), matches=matches,
                coverage=Coverage(resolved, len(matches), truncated),
                dependencies=frozenset(r.source for r in refs.values() if r.source is not None),
            )

        return await self._call("resolve", body)

    async def count(self, filters: dict, group_by: str | None = None) -> ToolResult:
        """Exactly how many readable Records match metadata filters, optionally grouped (IR-750).

        Computed afresh on every call under the run's grant, so a paper the reader
        lost access to is never counted. There is no topic filter: a topic total
        is a screened subset, never a count.
        """
        if not valid_filters(filters) or (group_by is not None and group_by not in metadata.DATED_GROUPS):
            return ToolResult.unavailable("invalid_argument")

        async def body(conn):
            try:
                params, applied = await self._filters(conn, filters)
            except _Refused as refused:
                return ToolResult.unavailable(refused.reason)
            rows = await conn.fetch(
                f"""SELECT r.id, c.name AS classification, p.name AS psced, t.name AS record_type,
                          {_DATES}
                     FROM public.records_record r
                     LEFT JOIN public.records_classification c ON c.id = r.classification_id
                     LEFT JOIN public.records_pscedclassification p ON p.id = r.psced_id
                     LEFT JOIN public.records_recordtype t ON t.id = r.record_type_id
                    WHERE ($1::bigint IS NULL OR r.id = $1)""" + _filter_sql(2),
                self.scope, *params,
            )
            groups: dict = {}
            for row in rows:
                if group_by is not None:
                    groups[row[group_by]] = groups.get(row[group_by], 0) + 1
            fact = Count(
                total=len(rows), filters=tuple(sorted(applied)), group_by=group_by,
                groups=tuple(sorted((v, n) for v, n in groups.items() if v is not None)),
                ungrouped=groups.get(None, 0), scope_record_id=self.scope,
                population=frozenset(row["id"] for row in rows),
                undated=await self._undated(conn, params),
            )
            return ToolResult(OK if rows else NO_MATCH, count=fact,
                              coverage=Coverage(len(rows), len(rows)))

        return await self._call("count", body)

    async def _undated(self, conn, params: list) -> int | None:
        """Records a year range left out only for having no such year recorded (IR-1316)."""
        completed, published = params[3:5] != [None, None], params[6:8] != [None, None]
        if not completed and not published:
            return None
        blank = " OR ".join(sql for used, sql in (
            (completed, f"{COMPLETION_YEAR} IS NULL"), (published, "r.publication_year IS NULL")) if used)
        rest = [*params[:3], None, None, params[5], None, None, *params[8:]]
        # A recorded year must still be in its own range: only a blank one is forgiven.
        n = 2 + FILTER_PARAMS
        kept = "".join(
            f" AND ({sql} IS NULL OR ((${i}::int IS NULL OR {sql} >= ${i}) AND (${i + 1}::int IS NULL OR {sql} <= ${i + 1})))"
            for i, sql in ((n, COMPLETION_YEAR), (n + 2, "r.publication_year")))
        return await conn.fetchval(
            f"SELECT count(*) FROM public.records_record r WHERE ($1::bigint IS NULL OR r.id = $1) AND ({blank})"
            + _filter_sql(2) + kept, self.scope, *rest, *params[3:5], *params[6:8])

    async def list_records(self, filters: dict, limit: int | None = None, offset: int = 0,
                           sort: str = "title") -> ToolResult:
        """Readable Records matching metadata filters, with the exact total (IR-994).

        By title, or newest first by one of the three dates (IR-1316).
        `offset` pages through a long list: the next titles, in the same order.
        """
        cap = metadata.MAX_LISTED if limit is None else limit
        if (not valid_filters(filters) or not _is_int(cap) or not 0 < cap <= metadata.MAX_LISTED
                or not _is_int(offset) or offset < 0 or sort not in _ORDERS):
            return ToolResult.unavailable("invalid_argument")

        async def body(conn):
            try:
                params, applied = await self._filters(conn, filters)
            except _Refused as refused:
                return ToolResult.unavailable(refused.reason)
            rows = await conn.fetch(
                f"""SELECT r.id AS record_id, r.title, {_DATES},
                          cs.id AS chunk_set_id, cs.extraction_hash
                     FROM public.records_record r
                     LEFT JOIN iris_ai.research_chunksets() cs ON cs.record_id = r.id AND cs.is_active
                    WHERE ($1::bigint IS NULL OR r.id = $1)""" + _filter_sql(2)
                + f" ORDER BY {_ORDERS[sort]}r.title, r.id",
                self.scope, *params,
            )
            named = rows[offset:offset + cap]
            handles = await self._handles(conn, [("R", r["record_id"], r["chunk_set_id"], None) for r in named])
            records = tuple(
                RecordRef(h, r["record_id"], r["title"],
                          Source(r["record_id"], r["chunk_set_id"], r["extraction_hash"])
                          if r["chunk_set_id"] is not None else None, **_dates(r))
                for h, r in zip(handles, named))
            fact = Count(total=len(rows), filters=tuple(sorted(applied)), scope_record_id=self.scope,
                         population=frozenset(r["record_id"] for r in rows),
                         undated=await self._undated(conn, params))
            return ToolResult(OK if rows else NO_MATCH, records=records, count=fact,
                              coverage=Coverage(len(records), len(rows), offset + len(records) < len(rows)))

        return await self._call("list_records", body)

    async def details(self, handles) -> ToolResult:
        """What was recorded for papers this run named, by paper handle (IR-1278).

        Read under the grant like every tool, so a Record the reader may not read
        now, or one outside a Paper Chat's scope, is the same unknown handle as one
        never issued. A handle that does not read is left out, and coverage counts it.
        """
        if (not isinstance(handles, (list, tuple)) or not 0 < len(handles) <= MAX_DETAILS_PAPERS
                or not all(isinstance(h, str) for h in handles)):
            return ToolResult.unavailable("invalid_argument")
        wanted = list(dict.fromkeys(handles))

        async def body(conn):
            bound = await conn.fetch(
                """SELECT h.handle, h.record_id FROM iris_ai.research_handle h
                     JOIN public.records_record r ON r.id = h.record_id
                    WHERE h.handle = ANY($1::text[]) AND left(h.handle, 1) = 'R' AND h.run_id = $2
                      AND h.expires_at > now() AND ($3::bigint IS NULL OR r.id = $3)""",
                wanted, self.run_id, self.scope,
            )
            record_of = {row["handle"]: row["record_id"] for row in bound}
            rows = {row["id"]: row for row in await conn.fetch(DETAILS_SQL, sorted(set(record_of.values())))
                    } if record_of else {}
            found = tuple(_paper_details_from_row(h, rows[record_of[h]]) for h in wanted if record_of.get(h) in rows)
            coverage = Coverage(len(found), len(wanted))
            if not found:
                # Unreadable now is indistinguishable from never issued.
                return ToolResult.unavailable("unknown_handle", coverage=coverage)
            return ToolResult(OK if len(found) == len(wanted) else PARTIAL, details=found, coverage=coverage)

        return await self._call("paper_details", body)

    async def list_figures(self, record_handle: str) -> ToolResult:
        """The paper's Figures in page order: page and printed caption, never the machine description (IR-1440)."""
        def shown(found, source):
            refs = tuple(FigureRef(f.figure_id, f.page, f.caption, source) for f in found[:FIGURES_LISTED])
            return ToolResult(OK if refs else NO_MATCH, figures=refs, dependencies=frozenset({source}),
                              coverage=Coverage(len(refs), len(found), len(found) > len(refs)))

        return await self._figure_call("list_figures", record_handle,
                                       lambda grant, record_id: self.figures.listed(grant, record_id), shown)

    async def view_figure(self, record_handle: str, figure_id: int) -> ToolResult:
        """One Figure's image, if this reader may have it sent now (IR-1440)."""
        def shown(found, source):
            figure, image = found
            return ToolResult(OK, figures=(FigureRef(figure.figure_id, figure.page, figure.caption, source),),
                              image=image, dependencies=frozenset({source}), coverage=Coverage(1, 1))

        return await self._figure_call("view_figure", record_handle,
                                       lambda grant, record_id: self.figures.opened(grant, record_id, figure_id), shown)

    async def _figure_call(self, name: str, record_handle: str, ask, shown) -> ToolResult:
        """Ask Django under the run's grant with no connection held, then check the paper again and journal."""
        found = before = None
        if self.figures is not None:
            try:
                async with self._session() as conn:
                    _, before, _ = await self._resolve(conn, record_handle, "R")
                    grant = await self._grant(conn)
            except _Refused:
                before = None  # `_call` below reports a run that has ended.
            if before is not None:
                found = await ask(grant, before.record_id)

        async def body(conn):
            try:
                _, source, _ = await self._resolve(conn, record_handle, "R")
            except _Refused:
                source = None
            # A paper replaced while Django answered has other Figures.
            if source is None or found is None or source != before:
                return ToolResult.unavailable(NO_FIGURE)
            return shown(found, source)

        return await self._call(name, body)

    async def figures_current(self, wanted) -> frozenset:
        """Which of `wanted`, (record id, figure id) pairs, Django would still serve this reader (IR-1440)."""
        grant = await self._current_grant()
        if self.figures is None or not grant:
            return frozenset()
        kept = set()
        for record_id in sorted({record for record, _ in wanted}):
            listed = await self.figures.listed(grant, record_id) or ()
            kept |= {(record_id, figure.figure_id) for figure in listed}
        return frozenset(wanted) & kept

    async def reopen_figure(self, record_id: int, figure_id: int) -> Image | None:
        """A Figure an earlier worker opened, asked for again: its image is never stored (IR-1440)."""
        grant = await self._current_grant()
        if self.figures is None or not grant:
            return None
        found = await self.figures.opened(grant, record_id, figure_id)
        return found[1] if found else None

    async def attachments(self, ids) -> dict[str, tuple]:
        """Media type, width, height and base64 of each of `ids` in this run's Conversation (IR-1444).

        Empty once the run has ended or its reader may no longer read.
        """
        try:
            async with self._session() as conn:
                return await self._attachments(conn, ids)
        except _Refused:
            return {}

    async def _attachments(self, conn, ids) -> dict[str, tuple]:
        rows = await conn.fetch(
            """SELECT a.id, a.media_type, a.width, a.height, a.data FROM public.ai_chatattachment a
                WHERE a.id = ANY($1::uuid[]) AND a.owner_id = iris_authz.current_reader()
                  AND a.conversation_id = (SELECT r.conversation_id FROM iris_ai.ask_run r WHERE r.id = $2)""",
            list(ids), self.run_id)
        return {str(r["id"]): (r["media_type"], r["width"], r["height"], base64.b64encode(r["data"]).decode())
                for r in rows}

    async def view_attachment(self, attachment_id: str, *, turn: int, position: int) -> ToolResult:
        """One image the reader attached earlier in this Conversation (IR-1444)."""
        async def body(conn):
            found = (await self._attachments(conn, [attachment_id])).get(attachment_id)
            if found is None:
                return ToolResult.unavailable(NO_ATTACHMENT)
            media_type, width, height, data = found
            return ToolResult(OK, coverage=Coverage(1, 1), image=Attachment(
                attachment_id, position, media_type, width, height, turn=turn, data=data))

        return await self._call("view_attachment", body)

    async def _current_grant(self) -> str | None:
        try:
            async with self._session() as conn:
                return await self._grant(conn)
        except _Refused:
            return None

    async def _filters(self, conn, filters: dict) -> tuple[list, list]:
        """The `_filter_sql` parameters and the filters as applied, or raise _Refused.

        An unknown or ambiguous taxonomy name is refused, never ignored; case, hyphens and
        spacing do not matter (IR-995).
        """
        applied, ids = [], {}
        for name, (table, _) in metadata.TAXONOMIES.items():
            if name not in filters:
                continue
            rows = await conn.fetch(
                f"SELECT id, name FROM public.{table} "
                "WHERE btrim(regexp_replace(lower(name), '[^[:alnum:]]+', ' ', 'g')) = $1",
                metadata.fold(filters[name]))
            if not rows:
                raise _Refused("unknown_filter_value")
            if len(rows) > 1:
                raise _Refused("ambiguous_filter_value")
            ids[name] = rows[0]["id"]
            applied.append((name, rows[0]["name"]))
        applied += [(n, filters[n]) for n in (*metadata.YEARS, *metadata.DAYS, "is_ip") if n in filters]
        params = [ids.get("classification"), ids.get("psced"), ids.get("record_type"),
                  filters.get("year_from"), filters.get("year_to"), filters.get("is_ip"),
                  filters.get("published_from"), filters.get("published_to"),
                  *(_day(filters.get(n)) for n in metadata.DAYS)]
        return params, applied

    async def recall(self, record_ids) -> ToolResult:
        """Fresh paper handles for Records a Conversation showed, still readable now (IR-728).

        Unreadable, out-of-scope and missing Records are left out alike.
        """
        ids = [i for i in record_ids if _is_int(i)][:RECALL_LIMIT]

        async def body(conn):
            rows = await conn.fetch(
                """SELECT r.id AS record_id, r.title, cs.id AS chunk_set_id, cs.extraction_hash
                     FROM public.records_record r
                     JOIN iris_ai.research_chunksets() cs ON cs.record_id = r.id AND cs.is_active
                    WHERE r.id = ANY($1::bigint[]) AND ($2::bigint IS NULL OR r.id = $2)""",
                ids, self.scope,
            )
            found = {row["record_id"]: row for row in rows}
            ordered = [found[i] for i in ids if i in found]
            if not ordered:
                return ToolResult(NO_MATCH, coverage=Coverage(total=0))
            handles = await self._handles(
                conn, [("R", r["record_id"], r["chunk_set_id"], None) for r in ordered])
            records = tuple(
                RecordRef(h, r["record_id"], r["title"],
                          Source(r["record_id"], r["chunk_set_id"], r["extraction_hash"]))
                for r, h in zip(ordered, handles)
            )
            return ToolResult(OK, records=records, coverage=Coverage(len(records), len(records)),
                              dependencies=frozenset(r.source for r in records))

        return await self._call("recall", body)

    async def _recoverable_turn(self, conn, ordinal: int):
        """The stored Turn this run's reader may recover now, or None; one predicate for recovery and resume."""
        return await conn.fetchrow(
            f"""SELECT t.id, t.ordinal, t.question, t.answer, t.kind
                  FROM iris_ai.ask_run r
                  JOIN iris_ai.conversation c ON c.id = r.conversation_id AND c.reader_id = r.reader_id
                  JOIN iris_ai.turn t ON t.conversation_id = c.id
                 WHERE r.id = $1 AND c.deleted_at IS NULL
                   AND c.scope_record_id IS NOT DISTINCT FROM $3::bigint
                   AND t.ordinal = $2 AND t.ordinal <= r.base_revision AND {CURRENT_SOURCE_TURN}""",
            self.run_id, ordinal, self.scope,
        )

    async def _recoverable(self, conn, ordinal: int) -> bool:
        return await self._recoverable_turn(conn, ordinal) is not None

    async def recover_turn(self, ordinal: int) -> ToolResult:
        """An original Turn of this run's Conversation, with its cited passages re-bound (IR-735, ADR-049 §19).

        Only a Turn the run started from, in the reader's own live Conversation
        and Paper Chat scope, whose sources and counted Records are all still
        current for this reader. A Turn that is missing, deleted, another
        reader's or no longer readable is the same refusal. A citation whose
        passage is gone is left out; the Turn is not edited to hide it.
        """
        if not _is_int(ordinal) or ordinal < 1:
            return ToolResult.unavailable("invalid_argument")

        async def body(conn):
            turn = await self._recoverable_turn(conn, ordinal)
            # Missing, deleted and unreadable look alike.
            if turn is None:
                raise _Refused("unknown_turn")
            cited = await conn.fetch(
                "SELECT position, record_id, page, quote, revision FROM iris_ai.citation"
                " WHERE turn_id = $1 ORDER BY position", turn["id"])
            rows, positions = [], []
            for c in cited:
                chunk_set, _, extraction = (c["revision"] or "").partition(":")
                try:
                    chunk_set = int(chunk_set)
                except ValueError:
                    continue
                row = await conn.fetchrow(
                    """SELECT c.id, c.record_id, c.chunk_set_id, c.source_page, c.content, c.context_path,
                              r.title, cs.extraction_hash
                         FROM iris_ai.research_chunks() c
                         JOIN iris_ai.research_chunksets() cs ON cs.id = c.chunk_set_id AND cs.is_active
                         JOIN public.records_record r ON r.id = c.record_id
                        WHERE c.chunk_set_id = $1 AND c.record_id = $2 AND c.deleted_at IS NULL
                          AND cs.extraction_hash = $3 AND c.source_page IS NOT DISTINCT FROM $4::integer
                          AND c.content = $5 AND ($6::bigint IS NULL OR c.record_id = $6)
                        ORDER BY c.id LIMIT 1""",
                    chunk_set, c["record_id"], extraction, c["page"], c["quote"], self.scope,
                )
                if row is not None:
                    rows.append(row)
                    positions.append(c["position"])
            handles = await self._handles(
                conn, [("P", r["record_id"], r["chunk_set_id"], r["id"]) for r in rows])
            by_position = dict(zip(positions, handles))
            firsts = list({r["record_id"]: r for r in rows}.values())
            record_handles = await self._handles(
                conn, [("R", r["record_id"], r["chunk_set_id"], None) for r in firsts])
            records = tuple(
                RecordRef(h, r["record_id"], r["title"], Source(r["record_id"], r["chunk_set_id"], r["extraction_hash"]))
                for r, h in zip(firsts, record_handles))
            answer = in_prose(turn["answer"], lambda prose: MARKER.sub(
                lambda m: f"[{by_position[int(m.group(1))]}]" if int(m.group(1)) in by_position else "", prose))
            cut = len(answer) > RECOVER_CHARS
            # A cut never leaves half a handle behind.
            kept = PARTIAL_HANDLE.sub("", answer[:RECOVER_CHARS]) if cut else answer
            recovered = RecoveredTurn(
                ordinal=turn["ordinal"], question=turn["question"][:RECOVER_CHARS], answer=kept,
                kind=turn["kind"], truncated=cut or len(turn["question"]) > RECOVER_CHARS)
            passages = self._passages(None, rows, handles)
            return ToolResult(
                OK, records=records, passages=passages, turn=recovered,
                # A citation whose passage can no longer be found shows as a shortfall, never as full coverage.
                coverage=Coverage(len(passages), len(cited), len(passages) < len(cited)),
                dependencies=frozenset(p.source for p in passages))

        return await self._call("recover_turn", body)

    async def handoff_current(self, turns, sources) -> str | None:
        """None while a handoff's Turns and sources are all still current for this reader (IR-735).

        Checked as a claim checks it, under the run's grant, so a source revoked
        or replaced since the run began is noticed before the next send and the
        commit. "stale" otherwise, or the reason the run cannot continue.
        Journals nothing.
        """
        try:
            async with self._session() as conn:
                conversation_id = await conn.fetchval(
                    """SELECT c.id FROM iris_ai.ask_run r JOIN iris_ai.conversation c ON c.id = r.conversation_id
                        WHERE r.id = $1 AND c.deleted_at IS NULL""", self.run_id)
                if conversation_id is None:
                    return "run_ended"
                current = await conn.fetchval(
                    f"SELECT {CURRENT_HANDOFF} FROM (SELECT $1::uuid AS conversation_id, $2::integer[] AS turns,"
                    " $3::text[] AS sources) h", conversation_id, list(turns), list(sources))
                return None if current else "stale"
        except _Refused as refused:
            return refused.reason

    async def reauthorize(self, handles, counted=(), turns=()) -> str | None:
        """None when every recovered handle still reads its own source now (IR-724).

        A replacement worker's restored evidence confers nothing: each handle
        must resolve under the run's grant, scope and fence to the source it
        was issued on, each passage must still exist, and every Record an
        exact count counted must still be readable. "stale" otherwise, or the
        reason the run cannot continue. Journals nothing. Each original Turn the
        run recovered (`turns`) must still be one this reader may recover (IR-735).
        """
        try:
            async with self._session() as conn:
                for ordinal in turns:
                    if not await self._recoverable(conn, ordinal):
                        return "stale"
                for handle in handles:
                    try:
                        async with conn.transaction():
                            _, source, chunk_id = await self._resolve(conn, handle, str(handle)[:1])
                            if chunk_id is not None and not await conn.fetchval(
                                    """SELECT EXISTS (SELECT 1 FROM iris_ai.research_chunks()
                                        WHERE id = $1 AND chunk_set_id = $2 AND deleted_at IS NULL)""",
                                    chunk_id, source.chunk_set_id):
                                return "stale"
                    except _Refused:
                        return "stale"
                ids = sorted({i for i in counted if _is_int(i)})
                if ids and await conn.fetchval(
                        "SELECT count(*) FROM public.records_record WHERE id = ANY($1::bigint[])", ids) != len(ids):
                    return "stale"
        except _Refused as refused:
            return refused.reason
        return None

    async def journal(self, name: str, data: dict) -> bool:
        """Append a run event under the grant; False once the run has ended (IR-728)."""
        try:
            async with self._session() as conn:
                await RunStore._journal(conn, self.run_id, name, data)
            return True
        except _Refused:
            return False

    async def semantic_search(self, query: str) -> ToolResult:
        """One admitted query embedding, pinned to the current document space."""
        if self.embedding_provider is None or self.embedding_ledger is None:
            async def gated(conn):
                return ToolResult.unavailable("provider_gated", provider_operations=("embed_query", "rerank"))
            return await self._call("semantic_search", gated)
        if not isinstance(query, str) or not query.strip():
            return ToolResult.unavailable("invalid_argument")
        import asyncio
        from ai.admission.errors import AdmissionDenied
        from ai.admission.ledger import Request, Usage, estimate_tokens
        from ai.admission.scope import RunBinding
        from ai.ingestion.indexing import checked_vectors, space
        provider = self.embedding_provider
        binding = RunBinding(self.run_id, self.fence)
        try:
            async with self._session() as conn:
                pinned = await space(conn, provider)
            ticket = await self.embedding_ledger.admit(Request(
                operation="embed", purpose="query", purpose_version="query-1", lane="research",
                account=provider.account, models=(provider.model,), input_tokens=estimate_tokens(query),
                output_tokens=0), binding)
            usage = Usage()
            try:
                usage.sent = True
                response = await asyncio.wait_for(provider.embed([query], input_type="query"), ticket.timeout_seconds)
                vector = checked_vectors(response.vectors, 1, provider.dimensions)[0]
                usage.input_tokens, usage.output_tokens, usage.model = response.input_tokens, 0, provider.model
            finally:
                await ticket.settle(usage)
        except AdmissionDenied as refused:
            return ToolResult.unavailable(refused.reason)
        except _Refused as refused:
            return ToolResult.unavailable(refused.reason)

        async def body(conn):
            current = await space(conn, provider)
            if current["id"] != pinned["id"]:
                return ToolResult.unavailable("embedding_space_changed")
            rows = await conn.fetch(
                "WITH candidates AS (SELECT rv.record_id FROM iris_ai.research_record_vectors($1) rv"
                " WHERE ($2::bigint IS NULL OR rv.record_id=$2)"
                " ORDER BY rv.embedding OPERATOR(public.<=>) $3::public.vector LIMIT 20)"
                " SELECT c.*,r.title,cs.extraction_hash FROM iris_ai.research_chunks() c"
                " JOIN iris_ai.research_chunksets() cs ON cs.id=c.chunk_set_id AND cs.is_active"
                " JOIN public.records_record r ON r.id=c.record_id"
                " JOIN iris_ai.research_vectors($1) v ON v.chunk_id=c.id"
                " JOIN candidates cr ON cr.record_id=c.record_id"
                " WHERE c.deleted_at IS NULL AND ($2::bigint IS NULL OR c.record_id=$2)"
                " ORDER BY v.embedding OPERATOR(public.<=>) $3::public.vector,c.id LIMIT $4",
                pinned["id"], self.scope, json.dumps(vector), SEARCH_LIMIT)
            handles = await self._handles(conn, [("P",r["record_id"],r["chunk_set_id"],r["id"]) for r in rows])
            passages = self._passages(None, rows, handles)
            return ToolResult(OK if passages else NO_MATCH, passages=passages,
                coverage=Coverage(len(passages),None, len(passages)==SEARCH_LIMIT),
                dependencies=frozenset(p.source for p in passages))
        return await self._call("semantic_search", body)

    async def hybrid_search(self, query: str, limit: int = 10, filters: dict | None = None, *,
                            on_ranked=None) -> ToolResult:
        """Readable Passages by keyword and by meaning, narrowed by metadata (IR-886, ADR-049).

        Keyword, paper-first vector and flat vector candidates are fused by rank
        and, when configured and permitted, reranked. Every read is under the
        run's grant and the same row policy; a missing provider leaves keyword
        search answering and says so. Results are a sample, never a list of all.
        `on_ranked` receives the readable ranked rows before selection (IR-1433's harness).
        """
        filters = {} if filters is None else filters
        if (not isinstance(query, str) or not query.strip() or not _is_int(limit)
                or not valid_filters(filters)):
            return ToolResult.unavailable("invalid_argument")
        limit = max(1, min(limit, SEARCH_LIMIT))
        try:
            async with self._session() as conn:
                params, applied = await self._filters(conn, filters)
            vector, semantic = await self._query_vector(query)
            async with self._session() as conn:
                found = await self._candidates(conn, query, params, vector)
        except _Refused as refused:
            reason = refused.reason

            async def refused_body(conn):
                return ToolResult.unavailable(reason)
            return await self._call("hybrid_search", refused_body)
        fused = fuse_by_rank([found["keyword"], found["paper_first"], found["flat"]], key=lambda r: r["id"])
        ordered, rerank = await self._reranked(query, fused)
        semantic = found.get("semantic") or (semantic if vector is None else OK)
        signals = (("keyword", OK), ("semantic", semantic), ("rerank", rerank))
        truncated = (len(fused) > limit or found["keyword_total"] > CANDIDATES
                     or (vector is not None and len(found["flat"]) == CANDIDATES))

        async def body(conn):
            # Rechecked under this call's grant: a Passage unreadable now is dropped, not shown.
            still = set(await conn.fetchval(
                """SELECT coalesce(array_agg(c.id), '{}') FROM iris_ai.research_chunks() c
                     JOIN iris_ai.research_chunksets() cs ON cs.id = c.chunk_set_id AND cs.is_active
                     JOIN public.records_record r ON r.id = c.record_id
                    WHERE c.id = ANY($1::bigint[]) AND c.deleted_at IS NULL
                      AND ($2::bigint IS NULL OR c.record_id = $2)""",
                [r["id"] for r in ordered], self.scope))
            rows = [r for r in ordered if r["id"] in still]
            if on_ranked is not None:
                on_ranked(rows)
            undated = await self._undated(conn, params)
            if not rows:
                return ToolResult(NO_MATCH, coverage=Coverage(0, None, truncated, found["inspected"]),
                                  signals=signals, undated=undated)
            records, passages = await self._found(conn, rows, limit)
            coverage = Coverage(_retrieved(passages), None, truncated, found["inspected"])
            return ToolResult(OK, records=records, passages=passages, coverage=coverage,
                              dependencies=frozenset(p.source for p in passages), signals=signals,
                              undated=undated)

        return await self._call("hybrid_search", body)

    async def _query_vector(self, query: str):
        """(vector, None) from one admitted query embedding, or (None, why not)."""
        provider, ledger = self.embedding_provider, self.embedding_ledger
        if provider is None or ledger is None:
            return None, PROVIDER_GATED
        from ai.admission.errors import AdmissionDenied
        from ai.admission.ledger import Request, Usage, estimate_tokens
        from ai.admission.scope import RunBinding
        from ai.ingestion.indexing import checked_vectors, space

        binding = RunBinding(self.run_id, self.fence)
        try:
            async with self._session() as conn:
                pinned = await space(conn, provider)
            if self.space_id is not None and pinned["id"] != self.space_id:
                return None, SPACE_CHANGED
            cached = self._vectors.get((pinned["id"], query)) if self.cache_query_vectors else None
            if cached is not None:
                # The same text in the same space: no second admitted, paid embedding.
                return cached, None
            ticket = await ledger.admit(Request(
                operation="embed", purpose="query", purpose_version="query-1", lane="research",
                account=provider.account, models=(provider.model,), input_tokens=estimate_tokens(query),
                output_tokens=0), binding)
            usage = Usage()
            try:
                usage.sent = True
                try:
                    response = await asyncio.wait_for(provider.embed([query], input_type="query"),
                                                      ticket.timeout_seconds)
                    vector = checked_vectors(response.vectors, 1, provider.dimensions)[0]
                except Exception:
                    log.warning("query embedding failed", exc_info=True)
                    return None, PROVIDER_FAILED
                usage.input_tokens, usage.output_tokens, usage.model = response.input_tokens, 0, provider.model
            finally:
                await ticket.settle(usage)
        except AdmissionDenied as refused:
            return None, refused.reason
        self.space_id = pinned["id"]
        if self.cache_query_vectors:
            self._vectors[(pinned["id"], query)] = vector
        return vector, None

    async def _candidates(self, conn, query: str, params: list, vector) -> dict:
        """Each signal's ranked candidate rows, read under the grant and the filters."""
        inspected = await conn.fetchval(
            """SELECT count(DISTINCT cs.record_id) FROM iris_ai.research_chunksets() cs
                 JOIN public.records_record r ON r.id = cs.record_id
                WHERE cs.is_active AND ($1::bigint IS NULL OR cs.record_id = $1)""" + _filter_sql(2),
            self.scope, *params)
        keyword = await conn.fetch(KEYWORD_SQL, query, self.scope, CANDIDATES, *params)
        found = {"keyword": list(keyword), "keyword_total": keyword[0]["total"] if keyword else 0,
                 "paper_first": [], "flat": [], "inspected": inspected}
        if vector is None:
            return found
        from ai.admission.errors import AdmissionDenied
        from ai.ingestion.indexing import space
        try:
            current = (await space(conn, self.embedding_provider))["id"]
        except AdmissionDenied:
            current = None
        if current != self.space_id:
            found["semantic"] = SPACE_CHANGED
            return found
        found["paper_first"] = list(await conn.fetch(
            PAPER_FIRST_SQL, self.space_id, self.scope, json.dumps(vector), CANDIDATES, PAPER_FIRST_RECORDS,
            *params))
        found["flat"] = list(await conn.fetch(
            FLAT_SQL, self.space_id, self.scope, json.dumps(vector), CANDIDATES, *params))
        return found

    async def _reranked(self, query: str, rows: list) -> tuple[list, str]:
        """`rows` in the reranker's order, or unchanged with why not (IR-886)."""
        reranker, ledger = self.reranker, self.embedding_ledger
        if reranker is None or ledger is None:
            return rows, OFF
        if len(rows) < 2:
            return rows, OK
        from ai.admission.errors import AdmissionDenied
        from ai.admission.ledger import Request, Usage, estimate_tokens
        from ai.admission.scope import RunBinding

        binding = RunBinding(self.run_id, self.fence)
        texts = [r["content"] for r in rows]
        try:
            ticket = await ledger.admit(Request(
                operation="rerank", purpose="query", purpose_version="query-1", lane="research",
                account=reranker.account, models=(reranker.model,),
                input_tokens=estimate_tokens(query, *texts), output_tokens=0), binding)
            usage = Usage()
            try:
                usage.sent = True
                try:
                    response = await asyncio.wait_for(reranker.rerank(query, texts), ticket.timeout_seconds)
                    order = list(response.order)
                    if sorted(order) != list(range(len(rows))):
                        raise ValueError("incomplete rerank output")
                except Exception:
                    log.warning("rerank failed", exc_info=True)
                    return rows, PROVIDER_FAILED
                usage.input_tokens, usage.output_tokens, usage.model = response.input_tokens, 0, reranker.model
            finally:
                await ticket.settle(usage)
        except AdmissionDenied as refused:
            return rows, refused.reason
        return [rows[n] for n in order], OK

    async def _call_on_handle(self, name: str, body) -> ToolResult:
        """`_call` in a savepoint; a refused handle is journalled like any outcome."""
        async def wrapped(conn):
            try:
                async with conn.transaction():
                    return await body(conn)
            except _Refused as refused:
                return ToolResult.unavailable(refused.reason)

        return await self._call(name, wrapped)
