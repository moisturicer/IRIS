"""An AGENT investigation's completed steps, saved and restored (IR-724, ADR-049 §12, §14, §20).

After each completed step -- a model turn and every result of its tool
group -- a run saves the whole ordered Conversation with its stable call ids,
the source pointers its Investigation holds, the task and context it is
answering, its pin and bounds, and what it has spent. A replacement worker
restores it only while all of that still matches; `ResearchTools.reauthorize`
then rechecks every recovered source under the run's own grant. Restored
state confers nothing: an answer is still checked and its sources rechecked
before delivery.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass
from datetime import date
from typing import Optional

from ai.agent.protocol import (
    AgentRequest, BrokenExchange, IncompatibleContinuation, ModelTurn, Opaque, Pin, StopReason, Text,
    ToolCall, ToolGroup, ToolResult, User, check_history,
)
from ai.agent.tools import Investigation, ManuscriptRead, SeenFigure
from ai.domain.attachments import Attachment
from ai.domain.figures import Image
from ai.research.tools import Count, PassageRef, Reading, Source, Span

#: -2 adds the compact handoff the history opens with (IR-734); -3 adds the digest of the instructions and
#: tool schemas the history was sent under (IR-736). An earlier body is rebuilt, never misread.
FORMAT = "agent-checkpoint-4"


def _sources(entry) -> list[dict]:
    return [asdict(source) for source in sorted(entry.dependencies,
            key=lambda source: (source.record_id, source.chunk_set_id, source.extraction_hash))]


def _load_sources(raw) -> frozenset[Source]:
    if not isinstance(raw, list):
        raise ValueError("missing source manifest")
    if any(not isinstance(item, dict) or set(item) != {"record_id", "chunk_set_id", "extraction_hash"}
           or type(item["record_id"]) is not int or type(item["chunk_set_id"]) is not int
           or not isinstance(item["extraction_hash"], str) for item in raw):
        raise ValueError("invalid source manifest")
    sources = frozenset(Source(**source) for source in raw)
    if len(sources) != len(raw) or any(s.record_id < 1 or s.chunk_set_id < 1 or not s.extraction_hash
                                       for s in sources):
        raise ValueError("invalid source manifest")
    return sources


def prefix_digest(instructions: str, tools) -> str:
    """What opaque state in a history is bound to besides the pin: the exact prefix and tool schemas.

    A signed artifact can depend on them, so one saved under other bytes is
    never replayed even when the pin's version strings were not changed.
    """
    body = json.dumps({"instructions": instructions, "tools": [asdict(t) for t in tools]},
                      sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(body.encode()).hexdigest()


def task_key(question: str, prior, state: dict, *, handoff: Optional[int] = None,
             selection: Optional[dict] = None, attachments=(), earlier=()) -> str:
    """What the run is answering: the reader's words and the Conversation they follow.

    `handoff` is the compact handoff revision the Conversation opens with (IR-734).
    `selection` is the passage asked about as this claim found it (IR-581), so a
    step taken with it is never resumed once it is withdrawn. `attachments` and
    `earlier` are the reader's images it was asked with and may reopen (IR-1444).
    """
    body = json.dumps({
        "question": question,
        "prior": [[t.question, t.answer, t.kind] for t in prior],
        "state": state or {},
        **({"handoff": handoff} if handoff is not None else {}),
        **({"selection": selection} if selection is not None else {}),
        **({"attachments": list(attachments)} if attachments else {}),
        **({"earlier": [[e.turn, list(e.ids)] for e in earlier]} if earlier else {}),
    }, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(body.encode()).hexdigest()


# --- The Conversation --------------------------------------------------------------

def _item(item) -> dict:
    if isinstance(item, Text):
        return {"t": "text", "text": item.text}
    if isinstance(item, ToolGroup):
        return {"t": "tools", "calls": [{"id": c.id, "name": c.name, "arguments": c.arguments}
                                        for c in item.calls]}
    # Kept unread, to travel back only under the binding that produced it.
    return {"t": "opaque", "binding": list(item.binding), "field": item.field, "payload": item.payload}


def _entry(entry) -> dict:
    if isinstance(entry, User):
        return {"t": "user", "text": entry.text, "sources": _sources(entry),
                "unverified": entry.unverified_provenance,
                **({"images": [_attachment(i) for i in entry.images]} if entry.images else {})}
    if isinstance(entry, ToolResult):
        return {"t": "result", "call_id": entry.call_id, "content": entry.content,
                "sources": _sources(entry), "control_only": entry.control_only,
                "metadata_only": entry.metadata_only,
                **({"attachment": _attachment(entry.image)} if isinstance(entry.image, Attachment)
                   else {"image": _image(entry.image)} if entry.image is not None else {})}
    return {"t": "model", "stop": entry.stop.value, "reasoned": entry.reasoned,
            "input_tokens": entry.input_tokens, "output_tokens": entry.output_tokens,
            "items": [_item(i) for i in entry.items], "sources": _sources(entry),
            "unverified": entry.unverified_provenance}


def _image(image: Image) -> dict:
    """Which Figure was sent, never its image: a takeover asks Django for it again (IR-1440)."""
    return {"record_id": image.record_id, "figure_id": image.figure_id, "media_type": image.media_type,
            "width": image.width, "height": image.height}


def _attachment(image: Attachment) -> dict:
    """Which of the reader's images was sent, never its bytes: a takeover reads them again (IR-1444)."""
    return {"id": image.id, "position": image.position, "media_type": image.media_type,
            "width": image.width, "height": image.height, "turn": image.turn}


def _load_item(raw: dict):
    kind = raw["t"]
    if kind == "text":
        return Text(raw["text"])
    if kind == "tools":
        return ToolGroup(tuple(ToolCall(c["id"], c["name"], c["arguments"]) for c in raw["calls"]))
    if kind == "opaque":
        return Opaque(binding=tuple(raw["binding"]), field=raw["field"], payload=raw["payload"])
    raise ValueError(kind)


def _load_entry(raw: dict):
    kind = raw["t"]
    if kind == "user":
        return User(raw["text"], _load_sources(raw["sources"]), raw["unverified"] is True,
                    tuple(Attachment(**i) for i in raw.get("images", ())))
    if kind == "result":
        return ToolResult(raw["call_id"], raw["content"], _load_sources(raw["sources"]),
                          raw["control_only"] is True, raw.get("metadata_only") is True,
                          Image(**raw["image"]) if raw.get("image")
                          else Attachment(**raw["attachment"]) if raw.get("attachment") else None)
    if kind == "model":
        return ModelTurn(items=tuple(_load_item(i) for i in raw["items"]), stop=StopReason(raw["stop"]),
                         reasoned=bool(raw["reasoned"]), input_tokens=raw["input_tokens"],
                         output_tokens=raw["output_tokens"],
                         dependencies=_load_sources(raw["sources"]),
                         unverified_provenance=raw["unverified"] is True)
    raise ValueError(kind)


def _complete(pin: Pin, history: list) -> bool:
    """Every tool group answered, in order, and every artifact under this pin's binding."""
    try:
        check_history(AgentRequest(pin=pin, instructions="", history=tuple(history)))
    except (BrokenExchange, IncompatibleContinuation):
        return False
    pending: list[str] = []
    for entry in history:
        if isinstance(entry, ModelTurn):
            pending = [c.id for i in entry.items if isinstance(i, ToolGroup) for c in i.calls]
        elif isinstance(entry, ToolResult) and pending:
            pending.pop(0)
    return not pending


# --- The Investigation -------------------------------------------------------------

def _tuples(value):
    return tuple(_tuples(v) for v in value) if isinstance(value, list) else value


def _count(fact: Count) -> dict:
    return {"total": fact.total, "filters": [list(f) for f in fact.filters], "group_by": fact.group_by,
            "groups": [list(g) for g in fact.groups], "ungrouped": fact.ungrouped,
            "scope_record_id": fact.scope_record_id, "population": sorted(fact.population),
            "relative_to": fact.relative_to,
            **({"undated": fact.undated} if fact.undated is not None else {})}


def _load_count(raw: dict) -> Count:
    return Count(total=raw["total"], filters=_tuples(raw["filters"]), group_by=raw["group_by"],
                 groups=_tuples(raw["groups"]), ungrouped=raw["ungrouped"],
                 scope_record_id=raw["scope_record_id"], population=frozenset(raw["population"]),
                 relative_to=raw["relative_to"], undated=raw.get("undated"))


def _investigation(found: Investigation) -> dict:
    return {
        "passages": [{"handle": p.handle, "record_id": p.record_id, "page": p.page, "section": p.section,
                      "text": p.text, "source": asdict(p.source), "overlap": p.overlap}
                     for p in found.passages.values()],
        "papers": [[rid, handle, title] for rid, (handle, title) in found.papers.items()],
        "figures": sorted(found.figures), "exact": sorted(found.exact), "terms": sorted(found.terms),
        "reads": found.reads, "plan": list(found.plan), "plan_revision": found.plan_revision,
        "selected": list(found.selected) if found.selected is not None else None,
        "excluded": list(found.excluded) if found.excluded is not None else None,
        "seen": sorted((list(k) for k in found.seen), key=json.dumps),
        "tool_calls": found.tool_calls, "counts": [_count(c) for c in found.counts],
        "searched": found.searched, "outages": list(found.outages),
        "readings": {revision: _reading(read) for revision, read in found.readings.items()},
        "recovered": {str(ordinal): answer for ordinal, answer in found.recovered.items()},
        **({"dates": sorted(day.isoformat() for day in found.dates)} if found.dates else {}),
        **({"looked_at": {
            "listed": [asdict(seen) for seen in found.listed.values()], "opened": list(found.opened),
            "sent": found.images_sent, "withheld": found.images_withheld, "withdrawn": found.images_withdrawn,
        }} if found.listed else {}),
        **({"reopened": {"images": [list(i) for i in found.reopened], "withheld": found.attachments_withheld}}
           if found.reopened or found.attachments_withheld else {}),
    }


def _restore_investigation(found: Investigation, raw: dict) -> None:
    found.passages = {p["handle"]: PassageRef(p["handle"], p["record_id"], p["page"], p["section"], p["text"],
                                              Source(**p["source"]), int(p.get("overlap", 0)))
                      for p in raw["passages"]}
    found.papers = {int(rid): (handle, title) for rid, handle, title in raw["papers"]}
    found.figures, found.exact, found.terms = set(raw["figures"]), set(raw["exact"]), set(raw["terms"])
    found.reads = int(raw["reads"])
    found.plan = tuple(dict(s) for s in raw["plan"])
    found.plan_revision = int(raw["plan_revision"])
    found.selected = tuple(raw["selected"]) if raw["selected"] is not None else None
    found.excluded = tuple(raw["excluded"]) if raw["excluded"] is not None else None
    found.seen = {_tuples(k) for k in raw["seen"]}
    found.tool_calls = int(raw["tool_calls"])
    found.counts = [_load_count(c) for c in raw["counts"]]
    found.searched = bool(raw["searched"])
    # A tool that failed before the takeover still qualifies the answer (IR-731).
    found.outages = [str(name) for name in raw["outages"]]
    # What the run read of each Manuscript, so a resumed answer reports the same coverage (IR-733).
    found.readings = {str(revision): _load_reading(read) for revision, read in raw.get("readings", {}).items()}
    # Original Turns recovered before the takeover (IR-735); a body from before it has none.
    found.recovered = {int(ordinal): str(answer) for ordinal, answer in raw.get("recovered", {}).items()}
    found.dates = {date.fromisoformat(day) for day in raw.get("dates", ())}
    looked_at = raw.get("looked_at") or {"listed": [], "opened": [], "sent": 0, "withheld": 0, "withdrawn": 0}
    found.listed = {seen["handle"]: SeenFigure(**seen) for seen in looked_at["listed"]}
    found.opened = {handle: found.listed[handle] for handle in looked_at["opened"]}
    found.images_sent, found.images_withheld, found.images_withdrawn = (
        int(looked_at[key]) for key in ("sent", "withheld", "withdrawn"))
    reopened = raw.get("reopened") or {"images": [], "withheld": 0}
    found.reopened = [(int(turn), int(position)) for turn, position in reopened["images"]]
    found.attachments_withheld = int(reopened["withheld"])


def _span(span: Optional[Span]) -> Optional[list]:
    return None if span is None else [span.first, span.last, span.first_page, span.last_page]


def _load_span(raw) -> Optional[Span]:
    return None if raw is None else Span(*raw)


def _reading(read: ManuscriptRead) -> dict:
    r = read.reading
    return {
        "record_id": read.record_id, "title": read.title,
        "handles": [[n, h] for n, h in sorted(read.handles.items())], "visible": sorted(read.visible),
        "reading": {"passages": r.passages, "covered": _span(r.covered),
                    "missing": [_span(s) for s in r.missing], "pages": r.pages,
                    "pages_no_passage_starts_on": list(r.pages_no_passage_starts_on),
                    "formulas": r.formulas, "captions": r.captions, "overlap_chars": r.overlap_chars,
                    "continue_after": r.continue_after, "title": r.title},
    }


def _load_reading(raw: dict) -> ManuscriptRead:
    r = raw["reading"]
    reading = Reading(passages=int(r["passages"]), covered=_load_span(r["covered"]),
                      missing=tuple(_load_span(s) for s in r["missing"]), pages=r["pages"],
                      pages_no_passage_starts_on=tuple(r["pages_no_passage_starts_on"]),
                      formulas=int(r["formulas"]), captions=int(r["captions"]),
                      overlap_chars=int(r["overlap_chars"]), continue_after=r["continue_after"],
                      title=r["title"])
    return ManuscriptRead(int(raw["record_id"]), raw["title"], reading,
                          handles={int(n): h for n, h in raw["handles"]}, visible={int(n) for n in raw["visible"]})


# --- Saving and restoring ----------------------------------------------------------

@dataclass(frozen=True)
class Restored:
    history: list
    steps: int
    stale: int
    budget: dict
    investigation: dict
    #: The handoff the history opens with: `revision`, `through`, `carried` and `body`, or None (IR-734).
    compaction: Optional[dict] = None
    #: `prefix_digest` of what the history was sent under; empty when none was recorded.
    prefix: str = ""

    def handles(self) -> list[str]:
        """Every handle the restored Investigation may cite or read again."""
        return [*(p["handle"] for p in self.investigation["passages"]),
                *(handle for _, handle, _ in self.investigation["papers"])]

    def counted(self) -> list[int]:
        return [i for c in self.investigation["counts"] for i in c["population"]]

    def turns(self) -> list[int]:
        """Original Turns recovered, whose text this history carries (IR-735)."""
        return sorted(int(ordinal) for ordinal in self.investigation.get("recovered", {}))

    def apply(self, found: Investigation) -> None:
        _restore_investigation(found, self.investigation)


def dump(*, pin: Pin, bounds, task: str, history, investigation: Investigation, budget,
         steps: int, stale: int, compaction: Optional[dict] = None, prefix: str = "") -> dict:
    return {
        "compaction": compaction,
        "format": FORMAT,
        # An empty digest matches nothing, so a body without one is never resumed.
        "prefix": prefix,
        "pin": pin.as_dict(), "bounds": asdict(bounds) if bounds is not None else None,
        "task": task, "steps": steps, "stale": stale,
        "budget": {"input": budget.input, "output": budget.output, "reported": budget.reported,
                   "attempts": budget.attempts},
        "history": [_entry(e) for e in history],
        "investigation": _investigation(investigation),
    }


def load(body, *, pin: Pin, bounds, task: str) -> Optional[Restored]:
    """The saved step, or None when it is not this run's to continue unchanged."""
    if not isinstance(body, dict) or body.get("format") != FORMAT:
        return None
    if body.get("pin") != pin.as_dict() or body.get("task") != task:
        return None
    if body.get("bounds") != (asdict(bounds) if bounds is not None else None):
        return None
    try:
        history = [_load_entry(e) for e in body["history"]]
        restored = Restored(history=history, steps=int(body["steps"]), stale=int(body["stale"]),
                            budget={k: int(body["budget"][k]) for k in ("input", "output", "reported", "attempts")},
                            investigation=body["investigation"], compaction=body.get("compaction"),
                            prefix=str(body.get("prefix") or ""))
        # Parsed in full now, so a malformed body is refused before anything is applied.
        _restore_investigation(Investigation(None), restored.investigation)
    except (KeyError, TypeError, ValueError, AttributeError):
        return None
    if restored.steps < 1 or not _complete(pin, history):
        return None
    return restored
