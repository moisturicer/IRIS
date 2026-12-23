"""AI-owned run and Conversation state in PostgreSQL (IR-722, IR-723, ADR-049 §10, §12, §21).

Each operation is one short transaction on its own connection; none is open
while an executor runs. Reader operations bind a `reader_session` grant
through `iris_authz.begin_research`; a run belongs to the grant's reader
alone, and anything else is the same NotFound as a missing row.

A queued run is durable work: workers find it by scanning (`claim_next`),
so a lost wakeup only delays it. Admission and dispatch each take one short
advisory lock to keep their populations exact.

Lock order is Conversation, then run. Only the holder of a run's current
fence may advance it; cancel and deletion move the fence.

Retention: an owner's Conversation deletion fences and removes its content
(questions, Turns, citations, journal) in one transaction. A deleted account
is purged the same way by `purge_departed`; a deactivated one is only
fenced. Attempt accounting carries no content and is kept.
"""

from __future__ import annotations

import hashlib
import base64
import json
import re
import uuid
from contextlib import asynccontextmanager
from dataclasses import dataclass
from typing import Mapping

import asyncpg

from ai.admission.scope import run_key
from ai.domain.attachments import UNAVAILABLE as ATTACHMENTS_UNAVAILABLE, Earlier
from ai.runs import anchor
from ai.infrastructure import db
from ai.runs.config import KIND_COMPACT
from ai.runs.executor import Compacted, PriorTurn, Result

APP_NAME = "iris-ai-runs"
ACTIVE = ("queued", "running")
TERMINAL = ("completed", "cancelled", "conflict", "expired", "failed", "deleted")
#: A reader may retry a run that ended without an answer and left the Conversation as it was (IR-726).
RETRYABLE = ("cancelled", "expired", "failed")

# An exact count stands only while the reader may still read every Record it
# counted; the row policy decides (IR-750). Correlated on Turn `t`.
COUNTED_UNREADABLE = """EXISTS (
    SELECT 1 FROM jsonb_array_elements(t.facts) fact,
                  jsonb_array_elements_text(coalesce(fact->'population', '[]'::jsonb)) counted(id)
     WHERE NOT EXISTS (SELECT 1 FROM public.records_record r WHERE r.id=counted.id::bigint))"""

#: Research a rebuilt investigation discarded no longer backs its answer (IR-724).
REBUILT = "rebuilt"
# Every source used by research, including uncited and legacy revisions, must
# still be current before its derived answer can be replayed or recalled.
# Correlated on Turn `{t}`.
_OWN_REVISIONS = """
      SELECT ci.revision FROM iris_ai.citation ci WHERE ci.turn_id={t}.id
      UNION
      SELECT jsonb_array_elements_text(ev.data->'sources') AS revision
        FROM iris_ai.run_event ev WHERE ev.run_id={t}.run_id AND ev.name='tool'
         AND ev.sequence > coalesce((
             SELECT max(rb.sequence) FROM iris_ai.run_event rb
              WHERE rb.run_id=ev.run_id AND rb.name='recovery' AND rb.data->>'outcome'='""" + REBUILT + """'), 0)"""
_OWN_SOURCES_CURRENT = """NOT EXISTS (
    SELECT 1 FROM (""" + _OWN_REVISIONS + """
    ) dependency WHERE dependency.revision IS NOT NULL AND NOT EXISTS (
      SELECT 1 FROM iris_ai.research_chunksets() cs WHERE cs.is_active
        AND cs.id::text || ':' || cs.extraction_hash=dependency.revision))
  AND NOT """ + COUNTED_UNREADABLE.replace("t.facts", "{t}.facts")

# Label for a Turn with no stored sources: its citations and journal (IR-994).
LEGACY_SOURCES = """SELECT coalesce(jsonb_agg(jsonb_build_object(
        'record_id', cs.record_id, 'chunk_set_id', cs.id, 'extraction_hash', cs.extraction_hash)), '[]')
      FROM iris_ai.research_chunksets() cs
     WHERE cs.is_active AND cs.id::text || ':' || cs.extraction_hash IN (""" + _OWN_REVISIONS.replace("{t}", "t") + ")"

#: Journal event naming the earlier Turns a claim carried as history or compacted (IR-721).
CARRIED = "carried"
# A Turn's answer may restate any earlier Turn it was given as history, so it
# stands only while that Turn does, and so on back through what that Turn
# carried. Recorded at claim, never inferred: a run claimed before IR-721 has no
# `carried` event and is judged by its own sources alone.
CURRENT_SOURCE_TURN = """NOT EXISTS (
    WITH RECURSIVE carried(id, run_id) AS (
      SELECT t.id, t.run_id
      UNION
      SELECT p.id, p.run_id FROM carried c
        JOIN iris_ai.run_event ce ON ce.run_id=c.run_id AND ce.name='""" + CARRIED + """'
        CROSS JOIN LATERAL jsonb_array_elements_text(ce.data->'turns') o(ordinal)
        JOIN iris_ai.turn p ON p.conversation_id=t.conversation_id AND p.ordinal=o.ordinal::int)
    SELECT 1 FROM carried c JOIN iris_ai.turn d ON d.id=c.id
     WHERE NOT (""" + _OWN_SOURCES_CURRENT.replace("{t}", "d") + "))"

# A handoff stands only while every Turn it compacts would still be carried and
# every source its findings name is still current; correlated on handoff `h` (IR-734).
CURRENT_HANDOFF = """NOT EXISTS (
    SELECT 1 FROM iris_ai.turn t
     WHERE t.conversation_id=h.conversation_id AND t.ordinal = ANY(h.turns)
       AND NOT (""" + CURRENT_SOURCE_TURN + """))
  AND NOT EXISTS (
    SELECT 1 FROM unnest(h.sources) dependency(revision) WHERE NOT EXISTS (
      SELECT 1 FROM iris_ai.research_chunksets() cs WHERE cs.is_active
        AND cs.id::text || ':' || cs.extraction_hash=dependency.revision))"""


def shown_facts(facts) -> list[dict]:
    """A Turn's facts as a reader sees them: allowlisted keys, never the counted Records (IR-750)."""
    shown = []
    for fact in facts or ():
        if fact.get("kind") == "exact_count":
            shown.append({
                **{k: fact.get(k) for k in ("kind", "total", "filters", "group_by", "groups", "ungrouped")},
                "scope": "paper_chat" if fact.get("scope_record_id") is not None else "readable_records",
                "relative_to": fact.get("relative_to"),
            })
        elif fact.get("kind") == "keyword_sample":
            shown.append({"kind": "keyword_sample", "papers": fact.get("papers"), "exhaustive": False})
        elif fact.get("kind") == "reading_coverage":
            shown.append({
                **{k: fact.get(k) for k in ("kind", "title", "passages", "read", "complete", "pages",
                                            "pages_no_passage_starts_on", "formula_passages", "caption_passages")},
                "visual_interpretation": fact.get("visual_interpretation") is True, "exhaustive": False,
                **({"not_in_context": fact["not_in_context"]} if "not_in_context" in fact else {}),
            })
        elif fact.get("kind") == "stated_values":
            # Values the answer's own table states, each found in a passage its row cites (IR-1449).
            shown.append({
                **{k: fact.get(k) for k in ("kind", "row_name", "columns", "unit")},
                "rows": [{k: row[k] for k in ("label", "values", "citations", "at") if k in row}
                         for row in fact.get("rows") or ()],
                "chart_only": fact.get("chart_only") is True,
            })
    return shown

RUN_COLUMNS = (
    "id, reader_id, conversation_id, request_hash, question, base_revision, state, end_reason,"
    " deadline_at, allowance, pinned, fence, version, turn_id, created_at, finished_at,"
    " depth, started_at, retry_of"
)

#: Earlier Turns a claim carries, newest kept (IR-728).
PRIOR_TURNS = 20

ADMIT_LOCK = "iris_ai.admit"
DISPATCH_LOCK = "iris_ai.dispatch"


#: A Paper Chat grant ($2) reaches only its own Record's Conversations (IR-719).
IN_SCOPE = "($2::bigint IS NULL OR scope_record_id = $2)"
#: A grant with no Record scope reads every readable paper.
NO_SCOPE = 0
#: A paper title as the agent marks it in an answer.
TITLE = re.compile(r"«([^«»\n]{3,300})»")


def regions(bboxes, page_sizes) -> list[dict]:
    """A passage's rectangles as fractions of its page, for the reader's highlight; [] when unknown."""
    try:
        boxes = json.loads(bboxes) if isinstance(bboxes, str) else (bboxes or [])
        sizes = json.loads(page_sizes) if isinstance(page_sizes, str) else (page_sizes or {})
    except ValueError:
        return []
    out = []
    for box in boxes:
        try:
            page = int(box["page"])
            left, top, right, bottom = (float(box[k]) for k in ("left", "top", "right", "bottom"))
            width, height = (float(v) for v in sizes[str(page)])
        except (KeyError, TypeError, ValueError):
            continue
        if box.get("degenerate") or right <= left or bottom <= top or width <= 0 or height <= 0:
            continue
        clamp = lambda v: min(1.0, max(0.0, v))  # noqa: E731
        out.append({"page": page, "left": clamp(left / width), "top": clamp(top / height),
                    "right": clamp(right / width), "bottom": clamp(bottom / height)})
    return out


#: Tools that read a paper's text, as opposed to searching or counting.
READING_TOOLS = ("read_manuscript", "read_page", "open_passage", "outline", "recover_turn")


#: The longest title a reader may give a Conversation (IR-1160).
TITLE_MAX = 200

#: Conversation `c`'s title: the reader's own (IR-1160), else its first question.
_TITLE = """coalesce(c.title, (SELECT r.question FROM iris_ai.ask_run r
                            WHERE r.conversation_id = c.id AND r.question <> ''
                            ORDER BY r.created_at LIMIT 1), '')"""

#: `$4` appears in Conversation `c` as a question, or in an answer whose every source
#: (cited, or read by a tool) is still readable under the grant.
_MATCH = """(
    EXISTS (SELECT 1 FROM iris_ai.ask_run r
             WHERE r.conversation_id = c.id AND r.question IS NOT NULL
               AND position(lower($4::text) in lower(r.question)) > 0)
    OR EXISTS (
        SELECT 1 FROM iris_ai.turn t
         WHERE t.conversation_id = c.id
           AND position(lower($4::text) in lower(t.answer)) > 0
           AND NOT EXISTS (
               SELECT 1
                 FROM (SELECT ct.revision AS rev FROM iris_ai.citation ct WHERE ct.turn_id = t.id
                       UNION
                       SELECT s.rev
                         FROM iris_ai.run_event e
                        CROSS JOIN LATERAL jsonb_array_elements_text(
                              CASE WHEN jsonb_typeof(e.data -> 'sources') = 'array'
                                   THEN e.data -> 'sources' ELSE '[]'::jsonb END) AS s(rev)
                        WHERE e.run_id = t.run_id AND e.name = 'tool') d
                WHERE NOT EXISTS (
                    SELECT 1 FROM public.ai_chunkset cs
                      JOIN public.records_record rr ON rr.id = cs.record_id
                     WHERE cs.is_active AND cs.id::text || ':' || cs.extraction_hash = d.rev))))"""


class NotFound(Exception):
    pass


class Unauthorized(Exception):
    pass


class Fenced(Exception):
    """A superseded attempt tried to advance the run."""


class Conflict(Exception):
    def __init__(self, code: str, **detail):
        super().__init__(code)
        self.code = code
        self.detail = detail


class Busy(Exception):
    """Admission refused by a population bound; nothing was written."""

    def __init__(self, reason: str):
        super().__init__(reason)
        self.reason = reason


class _Raced(Exception):
    pass


@dataclass(frozen=True)
class Claim:
    fence: int
    question: str
    #: The pin persisted at admission (IR-727).
    pinned: dict | None = None
    #: The Conversation's Paper Chat scope, if any (IR-719).
    scope_record_id: int | None = None
    run_id: uuid.UUID | None = None
    #: The reader's stored grant, which the run's tools read under (IR-723).
    grant: str | None = None
    depth: str = "ordinary"
    allowance: dict | None = None
    remaining_seconds: float = 0.0
    #: Earlier Turns, oldest first, and the Conversation state they left (IR-728).
    prior: tuple[PriorTurn, ...] = ()
    state: dict | None = None
    #: The last completed step an earlier fence saved, unverified: `step` and `body` (IR-724).
    checkpoint: dict | None = None
    #: Tokens the shared ledger has charged this run over every fence, open
    #: and uncertain attempts at their reservation (IR-724).
    spent: dict | None = None
    #: The Conversation's latest handoff still valid now; `prior` then starts after it (IR-734).
    handoff: dict | None = None
    #: Summary attempts journalled for this run over every fence.
    compactions: int = 0
    #: Handoff revisions this run committed.
    committed: frozenset = frozenset()
    #: The passage the reader asked about, as admitted; rechecked before it reaches a model (IR-581).
    selection: anchor.Selection | None = None
    #: Ids of the images sent with this question, in order, and those of earlier Turns (IR-1444).
    attachments: tuple[str, ...] = ()
    earlier_attachments: tuple[Earlier, ...] = ()


#: Earlier Turns whose images a later question may reopen; the latest ones.
EARLIER_ATTACHMENT_TURNS = 20

#: The Manuscript revision a stored selection's Record is indexed from, for this reader, now (IR-581).
SELECTION_REVISION = ("CASE WHEN {col} IS NULL THEN NULL"
                      " ELSE iris_ai.research_source_revision((({col})->>'record_id')::bigint) END")


def selection_view(raw: dict | None, current: str | None) -> dict | None:
    """A stored selection as the reader is shown it: whole while readable, withheld otherwise (IR-581).

    `current` is the revision the Record is indexed from now; a different one
    keeps the passage but says it was selected on an earlier version.
    """
    if not raw:
        return None
    if current is None:
        return {"available": False}
    return {"available": True, "record_id": raw["record_id"], "page": raw["page"], "quote": raw["quote"],
            "manuscript_revision": raw["revision"], "current": current == raw["revision"]}


def _sources_json(sources) -> list[dict] | None:
    """A Turn's sources as stored; None when the executor did not say (IR-994)."""
    if sources is None:
        return None
    return [{"record_id": s.record_id, "chunk_set_id": s.chunk_set_id, "extraction_hash": s.extraction_hash}
            for s in sorted(sources, key=lambda s: (s.record_id, s.chunk_set_id, s.extraction_hash))]


def _sources_from_json(raw) -> frozenset:
    from ai.research.tools import Source  # research imports this module

    return frozenset(Source(**s) for s in raw or ())


def request_hash(question: str | None, conversation_id, base_revision, *, compaction: bool = False,
                 selection=None, attachments=()) -> str:
    body = {"q": question, "c": str(conversation_id) if conversation_id else None, "r": base_revision}
    if compaction:
        # An Ask's identity is unchanged; a compaction can never replay as one under the same key (IR-754).
        body["k"] = "compact"
    if selection is not None:
        # Absent from a plain question's identity, so every stored hash still matches (IR-581).
        body["s"] = selection.to_json()
    if attachments:
        body["a"] = [str(a) for a in attachments]
    return hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()


class RunStore:
    def __init__(self, dsn: str):
        self.dsn = dsn

    @asynccontextmanager
    async def _connect(self):
        try:
            async with db.connection(self.dsn, APP_NAME) as conn:
                yield conn
        except db.Exhausted:
            # Out of connections is a busy runtime, never a 500 (IR-1012).
            raise Busy("database") from None

    @staticmethod
    async def _verify(conn, grant: str | None) -> dict:
        """The grant's verified claims, bound for this transaction."""
        if not grant:
            raise Unauthorized
        try:
            return await conn.fetchval("SELECT iris_authz.begin_research($1, 'reader_session')", grant)
        except asyncpg.InsufficientPrivilegeError:
            raise Unauthorized from None

    @staticmethod
    def _stored_scope(token: str | None) -> int:
        """The Record scope a stored grant was issued for, or NO_SCOPE. Read from our own signed value."""
        try:
            part = (token or "").split(".")[2]
            rec = json.loads(base64.urlsafe_b64decode(part + "=" * (-len(part) % 4))).get("rec")
            return int(rec) if rec is not None else NO_SCOPE
        except (IndexError, ValueError, TypeError, AttributeError):
            return NO_SCOPE - 1

    @staticmethod
    def _reader(claims: dict) -> tuple[int, int | None]:
        scope = claims.get("rec")
        return int(claims["sub"]), int(scope) if scope is not None else None

    async def _principal(self, conn, grant: str | None) -> tuple[int, int | None]:
        """The verified reader and Paper Chat scope, bound for this transaction."""
        return self._reader(await self._verify(conn, grant))

    @staticmethod
    async def _journal(conn, run_id, name: str, data: dict) -> None:
        await conn.execute(
            """INSERT INTO iris_ai.run_event (run_id, sequence, name, data)
               SELECT $1, coalesce(max(sequence), 0) + 1, $2, $3
                 FROM iris_ai.run_event WHERE run_id = $1""",
            run_id, name, data,
        )

    @staticmethod
    async def _owned_run(conn, reader: int, scope: int | None, run_id) -> None:
        """Lock the run's Conversation; NotFound unless the reader's, alive and in scope."""
        conversation_id = await conn.fetchval(
            "SELECT conversation_id FROM iris_ai.ask_run WHERE id = $1 AND reader_id = $2",
            run_id, reader,
        )
        if conversation_id is None:
            raise NotFound
        alive = await conn.fetchval(
            f"""SELECT deleted_at IS NULL FROM iris_ai.conversation
                 WHERE id = $1 AND {IN_SCOPE} FOR UPDATE""",
            conversation_id, scope,
        )
        if not alive:
            raise NotFound

    async def admit(self, grant, *, key: str, question: str | None, conversation_id, base_revision,
                    deadline_seconds: int, allowance: dict, pinned: dict, depth: str = "ordinary",
                    max_queued: int | None = None,
                    max_active_per_reader: int | None = None,
                    compaction: bool = False, selection: anchor.Selection | None = None,
                    attachments: tuple = ()) -> tuple[dict, bool]:
        """The run for this request identity, and whether it is new.

        The queued run is committed before this returns; a caller notifies
        workers only afterwards. Raises Busy when a population is full.

        `compaction` admits the reader's request to condense an existing
        Conversation (IR-754): a run of its own, with no question and no Turn,
        under the same rules as an Ask -- one active run per Conversation, the
        revision the reader saw, the population bounds -- and its own allowance.
        """
        digest = request_hash(question, conversation_id, base_revision, compaction=compaction, selection=selection,
                              attachments=attachments)
        bounds = (max_queued, max_active_per_reader)
        async with self._connect() as conn:
            for _ in range(2):
                try:
                    async with conn.transaction():
                        return await self._admit(
                            conn, grant, key, question, conversation_id, base_revision,
                            digest, deadline_seconds, allowance, pinned, depth, bounds, compaction, selection,
                            tuple(attachments),
                        )
                except _Raced:
                    continue
        raise Conflict("request_in_flight")

    @staticmethod
    async def _bound_population(conn, reader: int, bounds) -> None:
        max_queued, per_reader = bounds
        if max_queued is None and per_reader is None:
            return
        await conn.execute("SELECT pg_advisory_xact_lock(hashtext($1))", ADMIT_LOCK)
        counts = await conn.fetchrow(
            """SELECT count(*) AS everyone, count(*) FILTER (WHERE reader_id = $1) AS reader
                 FROM iris_ai.ask_run WHERE state = ANY($2) AND deadline_at > now()""",
            reader, list(ACTIVE),
        )
        if per_reader is not None and counts["reader"] >= per_reader:
            raise Busy("reader_queue_full")
        if max_queued is not None and counts["everyone"] >= max_queued:
            raise Busy("queue_full")

    async def _admit(self, conn, grant, key, question, conversation_id, base_revision,
                     digest, deadline_seconds, allowance, pinned, depth, bounds, compaction=False, selection=None,
                     attachments=()):
        claims = await self._verify(conn, grant)
        reader, scope = self._reader(claims)
        existing = await conn.fetchrow(
            f"SELECT {RUN_COLUMNS} FROM iris_ai.ask_run WHERE reader_id = $1 AND request_key = $2",
            reader, key,
        )
        if existing is not None:
            deleted = await conn.fetchval(
                "SELECT deleted_at IS NOT NULL FROM iris_ai.conversation WHERE id = $1",
                existing["conversation_id"],
            )
            if deleted:
                raise NotFound
            if existing["request_hash"] != digest:
                raise Conflict("request_mismatch")
            return dict(existing), False
        if conversation_id is None:
            if compaction:
                # There is nothing to condense in a Conversation that does not exist.
                raise NotFound
            conversation_id = uuid.uuid4()
            await conn.execute(
                "INSERT INTO iris_ai.conversation (id, reader_id, scope_record_id) VALUES ($1, $2, $3)",
                conversation_id, reader, scope,
            )
            revision = 0
        else:
            found = await conn.fetchrow(
                """SELECT revision, scope_record_id FROM iris_ai.conversation
                    WHERE id = $1 AND reader_id = $2 AND deleted_at IS NULL FOR UPDATE""",
                conversation_id, reader,
            )
            if found is None:
                raise NotFound
            # Paper Chat may widen to every readable paper and back, in the same Conversation; it
            # never moves to another Record, and a general Conversation never narrows to one.
            if scope is not None and found["scope_record_id"] != scope:
                raise Conflict("scope_mismatch")
            revision = found["revision"]
            if base_revision != revision:
                raise Conflict("revision_conflict", revision=revision)
            await self._expire_overdue(conn, conversation_id)
            active = await conn.fetchval(
                "SELECT id FROM iris_ai.ask_run WHERE conversation_id = $1 AND state = ANY($2)",
                conversation_id, list(ACTIVE),
            )
            if active is not None:
                raise Conflict("run_in_progress", run_id=str(active))
        await self._bound_population(conn, reader, bounds)
        row = await conn.fetchrow(
            f"""INSERT INTO iris_ai.ask_run
                    (id, reader_id, conversation_id, request_key, request_hash, question,
                     base_revision, deadline_at, allowance, pinned, depth,
                     reader_grant, grant_expires_at, selection, attachments)
                VALUES ($1, $2, $3, $4, $5, $6, $7, now() + make_interval(secs => $8), $9, $10,
                        $11, $12, to_timestamp($13), $14, $15::uuid[])
                ON CONFLICT (reader_id, request_key) DO NOTHING
                RETURNING {RUN_COLUMNS}""",
            uuid.uuid4(), reader, conversation_id, key, digest, question, revision,
            float(deadline_seconds), allowance, pinned, depth, grant, claims["exp"],
            selection.to_json() if selection is not None else None, list(attachments),
        )
        if row is None:
            # A concurrent submission with this identity won; read it instead.
            raise _Raced
        await self._bind_attachments(conn, reader, conversation_id, attachments)
        await self._journal(conn, row["id"], "admitted", {})
        return dict(row), True

    @staticmethod
    async def _bind_attachments(conn, reader: int, conversation_id, attachments) -> None:
        """Give the reader's own images to the Conversation, all or none (IR-1444).

        One already sent here may be sent again: the reader edits or repeats a question.
        """
        if not attachments:
            return
        bound = await conn.fetch(
            """UPDATE public.ai_chatattachment SET conversation_id = $1
                WHERE id = ANY($2::uuid[]) AND owner_id = $3
                  AND (conversation_id IS NULL OR conversation_id = $1) RETURNING id""",
            conversation_id, list(attachments), reader,
        )
        if len(bound) != len(attachments):
            raise anchor.Refused(ATTACHMENTS_UNAVAILABLE)

    async def retry(self, grant, run_id, *, key: str, plan, max_queued: int | None = None,
                    max_active_per_reader: int | None = None) -> tuple[dict, bool]:
        """The new run that retries `run_id`, and whether this request admitted it (IR-726).

        Only the reader's own run that ended `cancelled`, `expired` or `failed`
        with its Conversation unmoved and no other run active in it. The new run
        is a separate AskRun, linked by `retry_of`, admitted like any submission:
        `plan(depth)` gives its deadline, allowance and pin, so it starts from
        the configured limits and the first run's allowance and charges stay as
        they were. Asking again -- by key or not -- finds the first retry.
        Raises Conflict("not_retryable") for any other run.
        """
        bounds = (max_queued, max_active_per_reader)
        async with self._connect() as conn:
            for _ in range(2):
                try:
                    async with conn.transaction():
                        return await self._retry(conn, grant, run_id, key, plan, bounds)
                except _Raced:
                    continue
        raise Conflict("request_in_flight")

    async def _retry(self, conn, grant, run_id, key, plan, bounds):
        claims = await self._verify(conn, grant)
        reader, scope = self._reader(claims)
        await self._owned_run(conn, reader, scope, run_id)
        original = await conn.fetchrow(
            f"SELECT {RUN_COLUMNS} FROM iris_ai.ask_run WHERE id = $1 FOR UPDATE", run_id,
        )
        conversation = await conn.fetchrow(
            "SELECT revision, scope_record_id FROM iris_ai.conversation WHERE id = $1",
            original["conversation_id"],
        )
        # The retry reads under this grant: its Record, or wider, never another Record.
        if scope is not None and conversation["scope_record_id"] != scope:
            raise Conflict("scope_mismatch")
        existing = await conn.fetchrow(
            f"SELECT {RUN_COLUMNS} FROM iris_ai.ask_run WHERE reader_id = $1 AND request_key = $2",
            reader, key,
        )
        if existing is not None:
            if existing["retry_of"] != run_id:
                raise Conflict("request_mismatch")
            return dict(existing), False
        first = await conn.fetchrow(
            f"SELECT {RUN_COLUMNS} FROM iris_ai.ask_run WHERE retry_of = $1", run_id,
        )
        if first is not None:
            return dict(first), False
        if (original["state"] not in RETRYABLE or original["question"] is None
                or (original["pinned"] or {}).get("kind") == KIND_COMPACT):
            raise Conflict("not_retryable")
        if conversation["revision"] != original["base_revision"]:
            raise Conflict("revision_conflict", revision=conversation["revision"])
        await self._expire_overdue(conn, original["conversation_id"])
        active = await conn.fetchval(
            "SELECT id FROM iris_ai.ask_run WHERE conversation_id = $1 AND state = ANY($2)",
            original["conversation_id"], list(ACTIVE),
        )
        if active is not None:
            raise Conflict("run_in_progress", run_id=str(active))
        await self._bound_population(conn, reader, bounds)
        deadline_seconds, allowance, pinned = plan(original["depth"])
        row = await conn.fetchrow(
            f"""INSERT INTO iris_ai.ask_run
                    (id, reader_id, conversation_id, request_key, request_hash, question,
                     base_revision, deadline_at, allowance, pinned, depth,
                     reader_grant, grant_expires_at, retry_of, selection, attachments)
                SELECT $1, $2, $3, $4, $5, $6, $7, now() + make_interval(secs => $8), $9, $10,
                       $11, $12, to_timestamp($13), $14, o.selection, o.attachments
                  FROM iris_ai.ask_run o WHERE o.id = $14
                ON CONFLICT (reader_id, request_key) DO NOTHING
                RETURNING {RUN_COLUMNS}""",
            uuid.uuid4(), reader, original["conversation_id"], key, original["request_hash"],
            original["question"], original["base_revision"], float(deadline_seconds), allowance, pinned,
            original["depth"], grant, claims["exp"], run_id,
        )
        if row is None:
            raise _Raced
        await self._journal(conn, row["id"], "admitted", {})
        return dict(row), True

    async def _expire_overdue(self, conn, conversation_id) -> None:
        """End active runs past their deadline, so a dead attempt cannot hold the Conversation."""
        overdue = await conn.fetch(
            """SELECT id FROM iris_ai.ask_run
                WHERE conversation_id = $1 AND state = ANY($2) AND deadline_at <= now() FOR UPDATE""",
            conversation_id, list(ACTIVE),
        )
        for run in overdue:
            await self._end(conn, run["id"], "expired", "deadline", move_fence=True)

    async def claim(self, run_id, *, worker: str, lease_seconds: int, executor: str | None,
                    reserved_units: int | Mapping[str, int]) -> Claim | None:
        """Take the run's lease under a new fence; None if it cannot run now.

        `executor` None accounts the attempt to the run's pinned executor, with
        `reserved_units` then given per executor name (IR-862).
        """
        async with self._connect() as conn:
            async with conn.transaction():
                return await self._claim(conn, run_id, worker, lease_seconds, executor, reserved_units)

    async def _claim(self, conn, run_id, worker, lease_seconds, executor, reserved_units):
        row = await conn.fetchrow(
            """UPDATE iris_ai.ask_run r
                  SET state = 'running', fence = r.fence + 1, lease_owner = $2,
                      lease_expires_at = now() + make_interval(secs => $3),
                      started_at = coalesce(r.started_at, clock_timestamp()), version = r.version + 1
                 FROM iris_ai.conversation c
                WHERE r.id = $1 AND c.id = r.conversation_id AND c.deleted_at IS NULL
                  AND r.state IN ('queued', 'running') AND r.deadline_at > now()
                  AND (r.lease_expires_at IS NULL OR r.lease_expires_at <= now())
            RETURNING r.fence, r.question, r.allowance, r.pinned, r.reader_grant, r.reader_id, c.scope_record_id,
                      r.depth, r.conversation_id, c.state, r.selection, r.attachments,
                      extract(epoch FROM r.deadline_at - now()) AS remaining""",
            run_id, worker, float(lease_seconds),
        )
        if row is None:
            overdue = await conn.fetchval(
                """SELECT id FROM iris_ai.ask_run
                    WHERE id = $1 AND state = ANY($2) AND deadline_at <= now() FOR UPDATE""",
                run_id, list(ACTIVE),
            )
            if overdue is not None:
                await self._end(conn, run_id, "expired", "deadline", move_fence=True)
            return None
        try:
            async with conn.transaction():
                reader, scope = await self._principal(conn, row["reader_grant"])
                if reader != row["reader_id"] or (scope is not None and scope != row["scope_record_id"]):
                    raise Unauthorized
        except Unauthorized:
            await self._end(conn, run_id, "failed", "authorization_expired", move_fence=True)
            return None
        used = await conn.fetchval(
            "SELECT count(*) FROM iris_ai.attempt_accounting WHERE run_id = $1", run_id,
        )
        if used >= row["allowance"]["max_attempts"]:
            await self._end(conn, run_id, "failed", "attempts_exhausted")
            return None
        if executor is None:
            # The executor the run is pinned to answers it (IR-862).
            executor = (row["pinned"] or {}).get("executor", "")
        if isinstance(reserved_units, Mapping):
            reserved_units = reserved_units.get(executor, 0)
        await conn.execute(
            """INSERT INTO iris_ai.attempt_accounting (run_id, fence, executor, reserved_units)
               VALUES ($1, $2, $3, $4)""",
            run_id, row["fence"], executor, reserved_units,
        )
        await self._journal(conn, run_id, "started", {"attempt": used + 1})
        # Only a handoff a completed run left opens later runs; a failed run's never does (IR-734).
        handoff = await conn.fetchrow(
            f"""SELECT h.revision, h.through_ordinal, h.body, h.turns FROM iris_ai.conversation_handoff h
                  JOIN iris_ai.ask_run hr ON hr.id = h.run_id
                 WHERE h.conversation_id = $1 AND hr.state = 'completed' AND h.through_ordinal >= 1
                   AND {CURRENT_HANDOFF}
                 ORDER BY h.revision DESC LIMIT 1""",
            row["conversation_id"],
        )
        prior = await conn.fetch(
            f"""SELECT question, answer, kind, ordinal, coalesce(sources, ({LEGACY_SOURCES})) AS sources,
                       (SELECT coalesce(jsonb_agg(jsonb_build_array(ci.record_id, ci.page) ORDER BY ci.position),
                                        '[]')
                          FROM iris_ai.citation ci WHERE ci.turn_id = t.id) AS cited
                  FROM iris_ai.turn t
                WHERE conversation_id = $1 AND ordinal > $3 AND {CURRENT_SOURCE_TURN}
                ORDER BY ordinal DESC LIMIT $2""",
            row["conversation_id"], PRIOR_TURNS, handoff["through_ordinal"] if handoff else 0,
        )
        carried = sorted({t["ordinal"] for t in prior} | set(handoff["turns"] if handoff else ()))
        if carried:
            await self._journal(conn, run_id, CARRIED, {"turns": carried})
        # The reader's own, so kept even where an answer's sources have changed (IR-1444).
        pictured = await conn.fetch(
            """SELECT ordinal, attachments FROM iris_ai.turn
                WHERE conversation_id = $1 AND cardinality(attachments) > 0
                ORDER BY ordinal DESC LIMIT $2""",
            row["conversation_id"], EARLIER_ATTACHMENT_TURNS,
        )
        compactions = await conn.fetchval(
            """SELECT count(*) FROM iris_ai.run_event
                WHERE run_id = $1 AND name = 'model' AND data->>'phase' = 'compact'""", run_id,
        )
        committed = await conn.fetch(
            "SELECT revision FROM iris_ai.conversation_handoff WHERE run_id = $1", run_id,
        )
        checkpoint = await conn.fetchrow(
            "SELECT step, body FROM iris_ai.run_checkpoint WHERE run_id = $1", run_id,
        )
        # Every fence's attempts, including one a dead worker left open (IR-725).
        spent = await conn.fetchrow(
            """SELECT coalesce(sum(charge_attempts), 0) AS attempts,
                      coalesce(sum(charge_input_tokens), 0) AS input_tokens,
                      coalesce(sum(charge_output_tokens), 0) AS output_tokens,
                      coalesce(sum(charge_cost_micros), 0) AS cost_micros
                 FROM public.ai_providerreservation WHERE run_key = $1""",
            run_key(run_id),
        )
        return Claim(fence=row["fence"], question=row["question"], pinned=row["pinned"],
                     scope_record_id=scope, run_id=run_id,
                     grant=row["reader_grant"], depth=row["depth"], allowance=row["allowance"],
                     remaining_seconds=float(row["remaining"]),
                     prior=tuple(PriorTurn(t["question"], t["answer"], t["kind"], t["ordinal"],
                                           _sources_from_json(t["sources"]),
                                           tuple((rid, page) for rid, page in t["cited"] or ()))
                                 for t in reversed(prior)),
                     state=row["state"], checkpoint=dict(checkpoint) if checkpoint else None,
                     spent={k: int(v) for k, v in spent.items()},
                     handoff=dict(handoff) if handoff else None, compactions=int(compactions),
                     committed=frozenset(r["revision"] for r in committed),
                     selection=anchor.Selection.from_json(row["selection"]) if row["selection"] else None,
                     attachments=tuple(str(a) for a in row["attachments"]),
                     earlier_attachments=tuple(Earlier(t["ordinal"], tuple(str(a) for a in t["attachments"]))
                                               for t in reversed(pictured)))

    async def claim_next(self, *, worker: str, lease_seconds: int, executor: str | None,
                         reserved_units: int | Mapping[str, int], deep_concurrency: int,
                         max_running_per_reader: int, serves: list[dict] | None = None) -> Claim | None:
        """Claim the next runnable run, or None.

        Overdue runs are expired first. Deep runs are preferred while fewer
        than `deep_concurrency` run, so they cannot starve, and never past
        it, so ordinary runs keep the other slots. A reader already running
        `max_running_per_reader` waits. A run whose grant will not cover a
        whole lease waits for its reader to reconnect, until its deadline.

        `serves` lists the pins this worker can answer (`executor`,
        `executor_version`, `agent`); a run pinned otherwise waits for a
        worker that can, until its deadline (IR-862). None claims any run.
        """
        async with self._connect() as conn:
            async with conn.transaction():
                await conn.execute("SELECT pg_advisory_xact_lock(hashtext($1))", DISPATCH_LOCK)
                await self._expire_all_overdue(conn)
                deep_running = await conn.fetchval(
                    """SELECT count(*) FROM iris_ai.ask_run
                        WHERE state = 'running' AND depth = 'deep' AND lease_expires_at > now()""",
                )
                deep_open = deep_running < deep_concurrency
                run_id = await conn.fetchval(
                    """SELECT r.id FROM iris_ai.ask_run r
                         JOIN iris_ai.conversation c ON c.id = r.conversation_id
                        WHERE c.deleted_at IS NULL AND r.deadline_at > now()
                          AND (r.state = 'queued'
                               OR (r.state = 'running' AND r.lease_expires_at <= now()))
                          AND r.grant_expires_at > now() + make_interval(secs => $3)
                          AND (r.depth = 'ordinary' OR $1)
                          AND (SELECT count(*) FROM iris_ai.ask_run o
                                WHERE o.reader_id = r.reader_id AND o.state = 'running'
                                  AND o.lease_expires_at > now()) < $2
                          AND ($4::jsonb IS NULL OR EXISTS (
                                SELECT 1 FROM jsonb_array_elements($4::jsonb) s
                                 WHERE s->'executor' = r.pinned->'executor'
                                   AND s->'executor_version' = r.pinned->'executor_version'
                                   -- A deterministic run has no `agent` key; its entry holds JSON null.
                                   AND nullif(s->'agent', 'null'::jsonb) IS NOT DISTINCT FROM r.pinned->'agent'))
                        ORDER BY (r.depth = 'deep') DESC, r.created_at
                        LIMIT 1""",
                    deep_open, max_running_per_reader, float(lease_seconds), serves,
                )
                if run_id is None:
                    return None
                return await self._claim(conn, run_id, worker, lease_seconds, executor, reserved_units)

    async def _expire_all_overdue(self, conn) -> None:
        overdue = await conn.fetch(
            """SELECT id FROM iris_ai.ask_run
                WHERE state = ANY($1) AND deadline_at <= now() FOR UPDATE SKIP LOCKED""",
            list(ACTIVE),
        )
        for run in overdue:
            await self._end(conn, run["id"], "expired", "deadline", move_fence=True)

    async def _end(self, conn, run_id, state: str, reason: str, *, move_fence=False,
                   reported_units: int | None = None) -> str:
        await conn.execute(
            f"""UPDATE iris_ai.ask_run
                   SET state = $2, end_reason = $3, finished_at = clock_timestamp(), lease_owner = NULL,
                       lease_expires_at = NULL, reader_grant = NULL, grant_expires_at = NULL,
                       version = version + 1
                       {", fence = fence + 1" if move_fence else ""}
                 WHERE id = $1""",
            run_id, state, reason,
        )
        # Unreported usage keeps its reservation.
        await conn.execute(
            """UPDATE iris_ai.attempt_accounting SET outcome = $2, reported_units = $3
                WHERE run_id = $1 AND outcome = 'reserved'""",
            run_id, state, reported_units,
        )
        # An ended run is never resumed; its evidence is not kept for one (IR-724).
        await conn.execute("DELETE FROM iris_ai.run_checkpoint WHERE run_id = $1", run_id)
        await self._journal(conn, run_id, state, {"reason": reason})
        return state

    async def save_checkpoint(self, run_id, fence: int, step: int, body: dict, *,
                              lease_seconds: int) -> None:
        """Replace the run's checkpoint after a completed step, and renew its lease (IR-724).

        Only the current fence of a running run, before its deadline, may
        write; anything else raises Fenced and writes nothing. A step never
        goes backwards.
        """
        async with self._connect() as conn:
            async with conn.transaction():
                renewed = await conn.fetchval(
                    """UPDATE iris_ai.ask_run
                          SET lease_expires_at = now() + make_interval(secs => $3)
                        WHERE id = $1 AND fence = $2 AND state = 'running' AND deadline_at > now()
                    RETURNING id""",
                    run_id, fence, float(lease_seconds),
                )
                if renewed is None:
                    raise Fenced
                saved = await conn.fetchval(
                    """INSERT INTO iris_ai.run_checkpoint (run_id, fence, step, body)
                       VALUES ($1, $2, $3, $4)
                       ON CONFLICT (run_id) DO UPDATE
                          SET fence = excluded.fence, step = excluded.step, body = excluded.body,
                              saved_at = now()
                        WHERE run_checkpoint.fence <= excluded.fence
                          AND run_checkpoint.step <= excluded.step
                    RETURNING step""",
                    run_id, fence, step, body,
                )
                if saved is None:
                    raise Fenced

    async def commit_handoff(self, run_id, fence: int, handoff) -> tuple[str, int | None]:
        """Commit a compact handoff for the run's Conversation (IR-734).

        ("committed", revision) only while the run holds its current fence
        before its deadline, the Conversation is undeleted at the revision the
        run started from, and every Turn and source it depends on is still
        current; otherwise ("stale", None), or ("fenced", None) for a
        superseded attempt. Nothing is written unless it commits.
        """
        async with self._connect() as conn:
            async with conn.transaction():
                conversation_id = await conn.fetchval(
                    "SELECT conversation_id FROM iris_ai.ask_run WHERE id = $1", run_id,
                )
                if conversation_id is None:
                    return "fenced", None
                conversation = await conn.fetchrow(
                    "SELECT revision, deleted_at FROM iris_ai.conversation WHERE id = $1 FOR UPDATE",
                    conversation_id,
                )
                run = await conn.fetchrow(
                    """SELECT r.state, r.fence, r.base_revision, r.deadline_at <= now() AS overdue,
                              r.reader_grant, r.reader_id, c.scope_record_id
                         FROM iris_ai.ask_run r JOIN iris_ai.conversation c ON c.id = r.conversation_id
                        WHERE r.id = $1 FOR UPDATE OF r""", run_id,
                )
                if run["state"] != "running" or run["fence"] != fence or run["overdue"]:
                    return "fenced", None
                if conversation["deleted_at"] is not None or conversation["revision"] != run["base_revision"]:
                    # A Turn committed meanwhile: what this summarizes is no longer the whole history.
                    return "stale", None
                # Its dependencies are checked as the reader reads them now, as a claim's are.
                try:
                    async with conn.transaction():
                        reader, scope = await self._principal(conn, run["reader_grant"])
                except Unauthorized:
                    return "stale", None
                if reader != run["reader_id"] or (scope is not None and scope != run["scope_record_id"]):
                    return "stale", None
                revision = await conn.fetchval(
                    "SELECT coalesce(max(revision), 0) + 1 FROM iris_ai.conversation_handoff"
                    " WHERE conversation_id = $1", conversation_id,
                )
                inserted = await conn.fetchval(
                    f"""INSERT INTO iris_ai.conversation_handoff
                           (conversation_id, revision, run_id, fence, base_revision, through_ordinal,
                            turns, sources, format, binding, usage, body)
                        SELECT $1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12
                          FROM (SELECT $1::uuid AS conversation_id, $7::integer[] AS turns,
                                       $8::text[] AS sources) h
                         WHERE {CURRENT_HANDOFF}
                     RETURNING revision""",
                    conversation_id, revision, run_id, fence, run["base_revision"], handoff.through_ordinal,
                    list(handoff.turns), list(handoff.sources), handoff.body.get("format", ""),
                    list(handoff.binding), handoff.usage, handoff.body,
                )
                if inserted is None:
                    return "stale", None
                return "committed", inserted

    async def _finishing(self, conn, run_id, fence: int):
        """Lock the Conversation and run to finish the run; `(run, conversation, ended)`.

        `ended` is the terminal state when nothing may be written: the run had
        already ended, or this call ended it because the Conversation, reader
        or deadline no longer allows its result. A superseded fence raises
        Fenced. Otherwise `ended` is None and the result may be committed.
        """
        conversation_id = await conn.fetchval(
            "SELECT conversation_id FROM iris_ai.ask_run WHERE id = $1", run_id,
        )
        if conversation_id is None:
            raise NotFound
        conversation = await conn.fetchrow(
            "SELECT revision, deleted_at FROM iris_ai.conversation WHERE id = $1 FOR UPDATE",
            conversation_id,
        )
        run = await conn.fetchrow(
            f"SELECT {RUN_COLUMNS}, now() AS now FROM iris_ai.ask_run WHERE id = $1 FOR UPDATE",
            run_id,
        )
        if run["state"] in TERMINAL:
            return run, conversation, run["state"]
        if run["fence"] != fence:
            raise Fenced
        if conversation["deleted_at"] is not None:
            return run, conversation, await self._end(conn, run_id, "deleted", "conversation_deleted")
        reader = await conn.fetchval("SELECT iris_authz.reader_status($1)", run["reader_id"])
        if reader != "active":
            return run, conversation, await self._end(conn, run_id, "cancelled", "reader_departed")
        if run["deadline_at"] <= run["now"]:
            return run, conversation, await self._end(conn, run_id, "expired", "deadline")
        if conversation["revision"] != run["base_revision"]:
            return run, conversation, await self._end(conn, run_id, "conflict", "revision_moved")
        return run, conversation, None

    async def commit_final(self, run_id, fence: int, result: Result) -> str:
        """Turn, citations, Conversation revision and terminal journal, atomically.

        Returns the run's terminal state. A run that already ended is left
        as it is; a superseded fence raises Fenced and writes nothing.
        """
        async with self._connect() as conn:
            async with conn.transaction():
                run, conversation, ended = await self._finishing(conn, run_id, fence)
                if ended is not None:
                    return ended
                conversation_id = run["conversation_id"]

                turn_id = uuid.uuid4()
                ordinal = conversation["revision"] + 1
                await conn.execute(
                    """INSERT INTO iris_ai.turn (id, conversation_id, run_id, ordinal, question, answer, kind, facts,
                                                sources, selection, attachments)
                       SELECT $1, $2, $3, $4, $5, $6, $7, $8, $9, r.selection, r.attachments
                         FROM iris_ai.ask_run r WHERE r.id = $3""",
                    turn_id, conversation_id, run_id, ordinal, run["question"], result.answer, result.kind,
                    list(result.facts), _sources_json(result.sources),
                )
                if result.citations:
                    await conn.executemany(
                        """INSERT INTO iris_ai.citation (turn_id, position, record_id, page, quote, revision)
                           VALUES ($1, $2, $3, $4, $5, $6)""",
                        [(turn_id, n, c.record_id, c.page, c.quote, c.revision)
                         for n, c in enumerate(result.citations, start=1)],
                    )
                await conn.execute(
                    "UPDATE iris_ai.conversation SET revision = $2, state = coalesce($3, state) WHERE id = $1",
                    conversation_id, ordinal, result.state,
                )
                await conn.execute(
                    "UPDATE iris_ai.ask_run SET turn_id = $2 WHERE id = $1", run_id, turn_id,
                )
                return await self._end(
                    conn, run_id, "completed", "answered", reported_units=result.reported_units,
                )

    async def commit_compaction(self, run_id, fence: int, result: Compacted) -> str:
        """End a manual compaction run (IR-754): `completed`, with no Turn and no new revision.

        Its handoff, if any, was committed by `commit_handoff` under this fence,
        and a later run opens with it only now that this run has completed.
        The gates are `commit_final`'s: a Stop, deletion, departed reader,
        deadline or moved revision ends it as that, and a handoff of a run
        that did not complete is never used. Fenced like a commit.
        """
        async with self._connect() as conn:
            async with conn.transaction():
                _, _, ended = await self._finishing(conn, run_id, fence)
                if ended is not None:
                    return ended
                return await self._end(
                    conn, run_id, "completed",
                    "compacted" if result.revision is not None else "nothing_to_compact",
                    reported_units=result.reported_units,
                )

    async def fail(self, run_id, fence: int, reason: str) -> None:
        """End a run the current attempt could not finish; fenced like a commit."""
        async with self._connect() as conn:
            async with conn.transaction():
                run = await conn.fetchrow(
                    "SELECT state, fence FROM iris_ai.ask_run WHERE id = $1 FOR UPDATE", run_id,
                )
                if run is None or run["state"] in TERMINAL or run["fence"] != fence:
                    return
                await self._end(conn, run_id, "failed", reason)

    async def cancel(self, grant, run_id, *, reader_projection=False) -> dict:
        """Stop: fence the run so no attempt can advance it. Idempotent."""
        async with self._connect() as conn:
            async with conn.transaction():
                reader, scope = await self._principal(conn, grant)
                await self._owned_run(conn, reader, scope, run_id)
                state = await conn.fetchval(
                    "SELECT state FROM iris_ai.ask_run WHERE id = $1 FOR UPDATE", run_id,
                )
                if state not in TERMINAL:
                    await self._end(conn, run_id, "cancelled", "stopped", move_fence=True)
                return await self._projection(conn, run_id, reader=reader_projection)

    async def status(self, grant, run_id, *, reader_projection=False) -> dict:
        """The run's projection. A reconnect renews an active run's grant."""
        async with self._connect() as conn:
            async with conn.transaction():
                claims = await self._verify(conn, grant)
                reader, scope = self._reader(claims)
                await self._owned_run(conn, reader, scope, run_id)
                # Only a grant of exactly the scope the run started with renews,
                # so a reconnect never widens (or narrows) what the run reads.
                started = await conn.fetchval("SELECT reader_grant FROM iris_ai.ask_run WHERE id = $1", run_id)
                if self._stored_scope(started) == (scope if scope is not None else NO_SCOPE):
                    await conn.execute(
                        """UPDATE iris_ai.ask_run r SET reader_grant = $2, grant_expires_at = to_timestamp($3)
                            WHERE r.id = $1 AND r.state = ANY($4)
                              AND r.grant_expires_at < to_timestamp($3)""",
                        run_id, grant, claims["exp"], list(ACTIVE),
                    )
                return await self._projection(conn, run_id, reader=reader_projection)

    @staticmethod
    async def _projection(conn, run_id, *, reader=False) -> dict:
        run = await conn.fetchrow(
            f"""SELECT {RUN_COLUMNS},
                       extract(epoch FROM coalesce(started_at, finished_at, now()) - created_at)
                           AS queued_seconds,
                       extract(epoch FROM finished_at - created_at) AS latency_seconds,
                       state = 'queued' AND grant_expires_at <= now() AS awaiting_reader
                  FROM iris_ai.ask_run WHERE id = $1""",
            run_id,
        )
        events = await conn.fetch(
            "SELECT sequence, name, data, created_at FROM iris_ai.run_event WHERE run_id = $1 ORDER BY sequence",
            run_id,
        )
        retried_by = await conn.fetchval("SELECT id FROM iris_ai.ask_run WHERE retry_of = $1", run_id)
        # What the model calls actually used, as the provider reported it.
        attempts = await conn.fetch(
            """SELECT charge_input_tokens, charge_output_tokens, charge_cost_micros
                 FROM public.ai_providerreservation
                WHERE run_key = $1 AND operation = 'llm' AND sent AND usage_reported ORDER BY id""",
            run_key(run_id),
        )
        usage = {
            "calls": len(attempts),
            "input_tokens": sum(a["charge_input_tokens"] for a in attempts),
            "output_tokens": sum(a["charge_output_tokens"] for a in attempts),
            "cost_usd": sum(a["charge_cost_micros"] for a in attempts) / 1_000_000,
            "last_input_tokens": attempts[-1]["charge_input_tokens"] if attempts else 0,
        }
        evidence = {}
        if reader:
            chosen = await conn.fetchrow(
                f"SELECT selection, attachments, {SELECTION_REVISION.format(col='selection')} AS current"
                " FROM iris_ai.ask_run WHERE id = $1", run_id,
            )
            evidence["selection"] = selection_view(chosen["selection"], chosen["current"])
            evidence["attachments"] = [str(a) for a in chosen["attachments"]]
            # Recheck every evidence dependency under begin_research's live RLS,
            # including papers read but not finally cited (ADR-049 §8), since the
            # last rebuild: what a rebuilt investigation discarded backs nothing (IR-724).
            rebuilt = max((event["sequence"] for event in events if event["name"] == "recovery"
                           and event["data"].get("outcome") == REBUILT), default=0)
            dependencies = {source for event in events
                            if event["name"] == "tool" and event["sequence"] > rebuilt
                            for source in event["data"].get("sources", [])}
            citations = await conn.fetch(
                "SELECT c.revision FROM iris_ai.citation c JOIN iris_ai.turn t ON t.id = c.turn_id"
                " WHERE t.run_id = $1", run_id,
            )
            dependencies.update(c["revision"] for c in citations)
            current = await conn.fetch(
                "SELECT cs.id::text || ':' || cs.extraction_hash AS revision"
                " FROM iris_ai.research_chunksets() cs JOIN public.records_record r ON r.id = cs.record_id"
                " WHERE cs.is_active AND cs.id::text || ':' || cs.extraction_hash = ANY($1::text[])",
                list(dependencies),
            ) if dependencies else []
            counted_unreadable = await conn.fetchval(
                f"SELECT EXISTS (SELECT 1 FROM iris_ai.turn t WHERE t.run_id = $1 AND {COUNTED_UNREADABLE})",
                run_id,
            )
            # The run's Turn also rests on every earlier Turn it carried (IR-721).
            carried_current = await conn.fetchval(
                f"SELECT NOT EXISTS (SELECT 1 FROM iris_ai.turn t WHERE t.run_id = $1"
                f" AND NOT ({CURRENT_SOURCE_TURN}))",
                run_id,
            )
            # Titles of the papers this run has read, for the reader's live phase.
            read = [source for event in events
                    if event["name"] == "tool" and event["data"].get("tool") in READING_TOOLS
                    for source in event["data"].get("sources", [])]
            chunksets = list(dict.fromkeys(int(s.split(":", 1)[0]) for s in read if s.split(":", 1)[0].isdigit()))
            titles = await conn.fetch(
                "SELECT cs.id, r.title FROM iris_ai.research_chunksets() cs"
                " JOIN public.records_record r ON r.id = cs.record_id WHERE cs.id = ANY($1::bigint[])",
                chunksets,
            ) if chunksets else []
            by_id = {row["id"]: row["title"] for row in titles}
            evidence["read_titles"] = list(dict.fromkeys(by_id[c] for c in chunksets if c in by_id))
            evidence["sources_available"] = (
                {row["revision"] for row in current} == dependencies and not counted_unreadable
                and carried_current)
        return {
            **evidence,
            "id": str(run["id"]),
            "conversation_id": str(run["conversation_id"]),
            "state": run["state"],
            "end_reason": run["end_reason"],
            "question": run["question"],
            "base_revision": run["base_revision"],
            "deadline_at": run["deadline_at"].isoformat(),
            "allowance": run["allowance"],
            "pinned": run["pinned"],
            "version": run["version"],
            "turn_id": str(run["turn_id"]) if run["turn_id"] else None,
            "created_at": run["created_at"].isoformat(),
            "finished_at": run["finished_at"].isoformat() if run["finished_at"] else None,
            "depth": run["depth"],
            "retry_of": str(run["retry_of"]) if run["retry_of"] else None,
            "retried_by": str(retried_by) if retried_by else None,
            # Queued on a lapsed grant: it starts once the reader reconnects.
            "awaiting_reader": bool(run["awaiting_reader"]),
            "started_at": run["started_at"].isoformat() if run["started_at"] else None,
            # Queue-inclusive: waiting counts against the deadline and the latency.
            "queued_seconds": float(run["queued_seconds"]),
            "latency_seconds": (float(run["latency_seconds"])
                                if run["latency_seconds"] is not None else None),
            "usage": usage,
            "events": [{**dict(e), "created_at": e["created_at"].isoformat()} for e in events],
        }

    async def reopen(self, grant, conversation_id, *, include_runs=False) -> dict:
        """The Conversation's committed Turns, in order, with their citations."""
        async with self._connect() as conn:
            async with conn.transaction(isolation="repeatable_read"):
                reader, scope = await self._principal(conn, grant)
                found = await conn.fetchrow(
                    f"""SELECT c.revision, {_TITLE} AS title FROM iris_ai.conversation c
                         WHERE c.id = $1 AND c.reader_id = $3 AND c.deleted_at IS NULL AND {IN_SCOPE}""",
                    conversation_id, scope, reader,
                )
                if found is None:
                    raise NotFound
                revision = found["revision"]
                turns = await conn.fetch(
                    f"""SELECT t.id, t.run_id, t.ordinal, t.question, t.answer, t.kind, t.facts, t.created_at, r.pinned,
                              {CURRENT_SOURCE_TURN} AS sources_available, t.selection, t.attachments,
                              {SELECTION_REVISION.format(col='t.selection')} AS selection_revision
                         FROM iris_ai.turn t JOIN iris_ai.ask_run r ON r.id = t.run_id
                        WHERE t.conversation_id = $1 ORDER BY t.ordinal""",
                    conversation_id,
                )
                citations = await conn.fetch(
                    """SELECT c.turn_id, c.position, c.record_id, c.page, c.quote, c.revision,
                              d.bboxes, cs.page_sizes
                         FROM iris_ai.citation c JOIN iris_ai.turn t ON t.id = c.turn_id
                         LEFT JOIN public.ai_chunkset cs
                           ON split_part(c.revision, ':', 1) ~ '^[0-9]+$'
                          AND cs.id = split_part(c.revision, ':', 1)::bigint
                         LEFT JOIN LATERAL (SELECT d.bboxes FROM public.ai_documentchunk d
                                             WHERE d.chunk_set_id = cs.id AND d.content = c.quote
                                             LIMIT 1) d ON true
                        WHERE t.conversation_id = $1 ORDER BY c.turn_id, c.position""",
                    conversation_id,
                )
                # Papers an answer names in «guillemets», linked only when the reader can read them.
                named = sorted({title.strip() for t in turns for title in TITLE.findall(t["answer"] or "")})
                papers = await conn.fetch(
                    """SELECT DISTINCT ON (lower(r.title)) r.id, r.title FROM public.records_record r
                        WHERE lower(r.title) = ANY($1::text[])
                          AND EXISTS (SELECT 1 FROM iris_ai.research_chunksets() cs WHERE cs.record_id = r.id)
                        ORDER BY lower(r.title), r.id""",
                    [n.lower() for n in named],
                ) if named else []
                by_title = {row["title"].lower(): row["id"] for row in papers}
                # Cited papers' titles, readable under the grant only (IR-1167).
                cited_titles = dict(await conn.fetch(
                    "SELECT id, title FROM public.records_record WHERE id = ANY($1::bigint[])",
                    list({c["record_id"] for c in citations}),
                )) if citations else {}
                run_ids = await conn.fetch(
                    "SELECT id FROM iris_ai.ask_run WHERE conversation_id = $1 ORDER BY created_at, id",
                    conversation_id,
                ) if include_runs else []
                runs = [await self._projection(conn, row["id"], reader=True) for row in run_ids]
        by_turn: dict = {}
        for c in citations:
            by_turn.setdefault(c["turn_id"], []).append(
                {"record_id": c["record_id"], "page": c["page"], "quote": c["quote"],
                 "revision": c["revision"], "regions": regions(c["bboxes"], c["page_sizes"]),
                 "title": cited_titles.get(c["record_id"])}
            )
        return {
            "id": str(conversation_id),
            "revision": revision,
            "title": found["title"],
            **({"runs": runs} if include_runs else {}),
            "turns": [{
                "id": str(t["id"]), "run_id": str(t["run_id"]), "ordinal": t["ordinal"],
                "question": t["question"],
                "answer": (t["answer"] if t["sources_available"] else
                           "This answer is unavailable because its sources changed or are no longer readable."),
                "kind": t["kind"],
                "created_at": t["created_at"].isoformat(),
                "pinned": t["pinned"],
                "selection": selection_view(t["selection"], t["selection_revision"]),
                "attachments": [str(a) for a in t["attachments"]],
                "citations": by_turn.get(t["id"], []) if t["sources_available"] else [],
                "facts": shown_facts(t["facts"]) if t["sources_available"] else [],
                "papers": [{"title": title, "record_id": by_title[title.lower()]}
                           for title in dict.fromkeys(m.strip() for m in TITLE.findall(t["answer"] or ""))
                           if title.lower() in by_title] if t["sources_available"] else [],
            } for t in turns],
        }

    async def list_conversations(self, grant, *, limit=50, q=None, before=None) -> list[dict]:
        """The reader's Conversations, newest activity first, titled by their first question.

        `q` matches questions, and answers only while their sources stay readable (the
        `reopen` rule). `before` is the (updated_at, id) of the last item already shown."""
        after, after_id = before or (None, None)
        async with self._connect() as conn:
            async with conn.transaction(isolation="repeatable_read"):
                reader, scope = await self._principal(conn, grant)
                rows = await conn.fetch(
                    f"""SELECT c.id, c.scope_record_id, c.title, c.updated_at
                          FROM (SELECT cv.id, cv.scope_record_id,
                                       coalesce(cv.title, (SELECT r.question FROM iris_ai.ask_run r
                                         WHERE r.conversation_id = cv.id AND r.question <> ''
                                         ORDER BY r.created_at LIMIT 1)) AS title,
                                       coalesce((SELECT max(r.created_at) FROM iris_ai.ask_run r
                                                  WHERE r.conversation_id = cv.id), cv.created_at) AS updated_at
                                  FROM iris_ai.conversation cv
                                 WHERE cv.reader_id = $1 AND cv.deleted_at IS NULL
                                   AND ($2::bigint IS NULL OR cv.scope_record_id = $2)) c
                         WHERE ($5::timestamptz IS NULL OR (c.updated_at, c.id) < ($5::timestamptz, $6::uuid))
                           AND ($4::text IS NULL OR {_MATCH})
                         ORDER BY c.updated_at DESC, c.id DESC LIMIT $3""",
                    reader, scope, limit, q, after, after_id,
                )
        return [{"id": str(r["id"]), "title": r["title"] or "", "record_id": r["scope_record_id"],
                 "updated_at": r["updated_at"].isoformat()} for r in rows]

    async def rename(self, grant, conversation_id, title: str | None) -> str:
        """Set the reader's own title; None or blank restores the first question. The title shown."""
        title = (title or "").strip() or None
        if title is not None and len(title) > TITLE_MAX:
            raise ValueError("title too long")
        async with self._connect() as conn:
            async with conn.transaction():
                reader, scope = await self._principal(conn, grant)
                shown = await conn.fetchval(
                    f"""UPDATE iris_ai.conversation c SET title = $4
                         WHERE c.id = $1 AND c.reader_id = $3 AND c.deleted_at IS NULL AND {IN_SCOPE}
                        RETURNING {_TITLE}""",
                    conversation_id, scope, reader, title,
                )
        if shown is None:
            raise NotFound
        return shown

    async def delete_conversation(self, grant, conversation_id) -> None:
        async with self._connect() as conn:
            async with conn.transaction():
                reader, scope = await self._principal(conn, grant)
                found = await conn.fetchval(
                    f"""SELECT id FROM iris_ai.conversation
                         WHERE id = $1 AND reader_id = $3 AND deleted_at IS NULL AND {IN_SCOPE}
                         FOR UPDATE""",
                    conversation_id, scope, reader,
                )
                if found is None:
                    raise NotFound
                await self._delete(conn, conversation_id)

    async def _delete(self, conn, conversation_id) -> None:
        """Fence first, then remove content; the caller holds the Conversation lock."""
        await conn.execute(
            "UPDATE iris_ai.conversation SET deleted_at = now(), state = '{}', title = NULL WHERE id = $1",
            conversation_id,
        )
        active = await conn.fetch(
            "SELECT id FROM iris_ai.ask_run WHERE conversation_id = $1 AND state = ANY($2) FOR UPDATE",
            conversation_id, list(ACTIVE),
        )
        for run in active:
            await self._end(conn, run["id"], "deleted", "conversation_deleted", move_fence=True)
        await conn.execute(
            """DELETE FROM iris_ai.run_event
                WHERE run_id IN (SELECT id FROM iris_ai.ask_run WHERE conversation_id = $1)""",
            conversation_id,
        )
        await conn.execute(
            """DELETE FROM iris_ai.research_handle
                WHERE run_id IN (SELECT id FROM iris_ai.ask_run WHERE conversation_id = $1)""",
            conversation_id,
        )
        # Derived context goes with what it was derived from (IR-734).
        await conn.execute("DELETE FROM iris_ai.conversation_handoff WHERE conversation_id = $1", conversation_id)
        await conn.execute(
            """DELETE FROM iris_ai.citation
                WHERE turn_id IN (SELECT id FROM iris_ai.turn WHERE conversation_id = $1)""",
            conversation_id,
        )
        await conn.execute("DELETE FROM iris_ai.turn WHERE conversation_id = $1", conversation_id)
        await conn.execute(
            # The hash would let a short question be guessed back.
            "UPDATE iris_ai.ask_run SET question = NULL, request_hash = '', selection = NULL, attachments = '{}'"
            " WHERE conversation_id = $1",
            conversation_id,
        )
        # Row policy: only as their owner. `purge_departed` binds nobody, and account
        # deletion already erased that person's images in Django (ADR-080).
        await conn.execute("DELETE FROM public.ai_chatattachment WHERE conversation_id = $1", conversation_id)

    async def purge_departed(self) -> int:
        """Delete every Conversation whose reader's account no longer exists."""
        purged = 0
        async with self._connect() as conn:
            readers = await conn.fetch(
                "SELECT DISTINCT reader_id FROM iris_ai.conversation WHERE deleted_at IS NULL",
            )
            for row in readers:
                async with conn.transaction():
                    status = await conn.fetchval(
                        "SELECT iris_authz.reader_status($1)", row["reader_id"],
                    )
                    if status != "gone":
                        continue
                    ids = await conn.fetch(
                        """SELECT id FROM iris_ai.conversation
                            WHERE reader_id = $1 AND deleted_at IS NULL FOR UPDATE""",
                        row["reader_id"],
                    )
                    for conversation in ids:
                        await self._delete(conn, conversation["id"])
                        purged += 1
        return purged
