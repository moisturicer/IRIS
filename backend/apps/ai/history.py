"""The verbatim history window: a token budget, not a Turn count.

Filled newest-first until the budget is reached. The newest Turn is always kept,
truncated if need be, so a follow-up never loses what immediately preceded it.

Counting is local, with the pinned `voyage-context-4` tokenizer plus a safety
margin: no vendor can size a prompt before it is sent. The answering model
differs, so the count is an estimate that only needs to be conservative and
monotonic.
"""

from __future__ import annotations

import copy
import math
from typing import TYPE_CHECKING, Optional, Sequence

from django.conf import settings

from apps.ai.chunking.tokens import count_tokens, truncate_to_tokens
from apps.ai.resolution import turn_qa_lines
from apps.ai.grants.reads import research_records

if TYPE_CHECKING:  # pragma: no cover - typing only
    from apps.ai.models import Turn

# Mirrored by `AI_HISTORY_TOKEN_BUDGET`, which a test holds to this value.
DEFAULT_HISTORY_TOKEN_BUDGET = 3000

# Mirrored by `AI_HISTORY_TOKEN_MARGIN`.
DEFAULT_TOKEN_MARGIN = 1.15

# A bound on the query, so a long Conversation is not read whole. For very short
# Turns this, not the budget, is the real ceiling.
HISTORY_CANDIDATE_LIMIT = 50

# Marks a cut, so the model does not read a truncated answer as whole.
TRUNCATION_MARKER = " [...]"


def history_token_budget() -> int:
    """Read per request, so a deployment can change it without a restart."""
    return int(
        getattr(settings, "AI_HISTORY_TOKEN_BUDGET", DEFAULT_HISTORY_TOKEN_BUDGET)
    )


def token_margin() -> float:
    """Below 1.0 is treated as 1.0."""
    margin = float(getattr(settings, "AI_HISTORY_TOKEN_MARGIN", DEFAULT_TOKEN_MARGIN))
    return max(margin, 1.0)


def estimate_tokens(text: str) -> int:
    """`text` in estimated answering-model tokens, rounded up after the margin."""
    return math.ceil(count_tokens(text) * token_margin())


def turn_tokens(turn: "Turn") -> int:
    """What `turn` costs in a prompt, measured on the lines it contributes, prefixes
    included.
    """
    return estimate_tokens("\n".join(turn_qa_lines([turn])))


def _clipped(turn: "Turn", budget: int) -> "Turn":
    """`turn` with its text cut to fit `budget`, answer first.

    Returns a shallow copy so the reader's transcript is untouched. It keeps the
    primary key and must never be saved.
    """
    clipped = copy.copy(turn)
    marker_cost = estimate_tokens(TRUNCATION_MARKER)
    question_cost = estimate_tokens(f"Q: {turn.question}")

    if question_cost + marker_cost > budget:
        clipped.question = _cut(turn.question, budget - estimate_tokens("Q: ") - marker_cost)
        clipped.answer = ""
        return clipped

    clipped.answer = _cut(
        turn.answer or "",
        budget - question_cost - estimate_tokens("\nA: ") - marker_cost,
    )
    return clipped


def _cut(text: str, estimated_budget: int) -> str:
    """`text` cut to `estimated_budget` estimated tokens (margin divided back out), marked."""
    if estimated_budget <= 0:
        return ""
    cut = truncate_to_tokens(text, math.floor(estimated_budget / token_margin()))
    if not cut.strip():
        return ""
    return cut.rstrip() + TRUNCATION_MARKER


def readable_record_ids(user, record_ids) -> set:
    """The ids among ``record_ids`` that ``user`` may read now."""
    if not record_ids:
        return set()
    return set(
        research_records(user).filter(pk__in=record_ids).values_list("pk", flat=True)
    )


def disclosable_record_ids(record_ids) -> set:
    """The ids among ``record_ids`` the disclosure check lets out now."""
    from apps.ai.composition import composition_root
    from apps.records.models import Record

    permits = composition_root().vendor_permits()
    return {record.pk for record in Record.objects.filter(pk__in=record_ids) if permits(record)}


def sendable_record_ids(user, record_ids) -> set:
    """The ids among `record_ids` whose text may reach a vendor for `user` now.

    Readability alone is not enough: an embargo set after an answer quoted a paper
    must stop that text too (ADR-052).
    """
    return disclosable_record_ids(readable_record_ids(user, record_ids))


def stale_citation_turn_ids(citations):
    """Turns derived from a missing, tombstoned or superseded chunk version.

    Record-only citations carry no version, so they also fail closed.
    """
    from django.db.models import Q

    return citations.filter(
        Q(chunk__isnull=True) | Q(chunk__deleted_at__isnull=False)
        | Q(chunk__chunk_set__is_active=False)
    ).values_list("turn_id", flat=True)


def sendable_turns(turns, user=None, *, allowed=None) -> list["Turn"]:
    """`turns` minus any citing unreadable, undisclosable or stale sources.

    A Turn built on a revoked or superseded source is dropped whole. `allowed` maps
    cited ids to the permitted ones (default `sendable_record_ids`).

    It goes by what a Turn cites, so an answer repeating a paper without citing it is
    not caught (ADR-052).
    """
    from apps.ai.models import TurnCitation

    if user is None and allowed is None:
        raise ValueError("sendable_turns needs a user or an allowed function")
    turns = list(turns)
    cited: dict[int, set] = {}
    citations = TurnCitation.objects.filter(turn_id__in=[turn.pk for turn in turns])
    stale = set(stale_citation_turn_ids(citations))
    for turn_id, record_id in citations.values_list("turn_id", "record_id"):
        cited.setdefault(turn_id, set()).add(record_id)
    every = set().union(*cited.values()) if cited else set()
    if not every:
        return turns
    permitted = sendable_record_ids(user, every) if allowed is None else set(allowed(every))
    return [turn for turn in turns
            if turn.pk not in stale and cited.get(turn.pk, set()) <= permitted]


def recent_window(turns, user=None, *, allowed=None) -> list["Turn"]:
    """The verbatim window over a Turn queryset: newest candidates, then the budget.

    With `user` or `allowed`, unsendable Turns are dropped before the budget is spent.
    """
    candidates = list(
        turns.in_model_history().order_by("-id")[:HISTORY_CANDIDATE_LIMIT]
    )[::-1]
    if user is not None or allowed is not None:
        candidates = sendable_turns(candidates, user, allowed=allowed)
    return history_window(candidates)


def history_window(
    turns: Sequence["Turn"], budget: Optional[int] = None
) -> list["Turn"]:
    """The Turns of `turns` (oldest first) that fit in `budget`.

    Fills newest-first and stops at the first Turn that will not fit: history with a
    hole in it is a conversation that did not happen. The newest is always returned.
    """
    if not turns:
        return []

    effective = history_token_budget() if budget is None else budget
    newest = turns[-1]
    newest_cost = turn_tokens(newest)
    if newest_cost > effective:
        return [_clipped(newest, effective)]

    window = [newest]
    spent = newest_cost
    for turn in reversed(turns[:-1]):
        cost = turn_tokens(turn)
        if spent + cost > effective:
            break
        window.append(turn)
        spent += cost
    return window[::-1]
