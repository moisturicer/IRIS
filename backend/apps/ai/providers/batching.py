"""Splitting texts into vendor-sized batches, by input tokens rather than item count
(ADR-015).
"""

from __future__ import annotations

from typing import Callable, Sequence

from apps.ai.chunking.tokens import count_tokens


def estimate_tokens(text: str) -> int:
    """What Voyage will charge `text` against the request budget, counted by the
    chunker's tokenizer. Unpadded: headroom belongs in the budget.
    """
    return count_tokens(text)


def batch_by_token_budget(
    texts: Sequence[str],
    budget: int,
    estimate: Callable[[str], int] = estimate_tokens,
) -> list[list[str]]:
    """Group `texts` into batches under `budget`, order preserved because vectors are
    matched back by position.

    A single text over the budget is sent alone, not split, so the vendor rejects it
    visibly.
    """
    if budget <= 0:
        raise ValueError(f"budget must be positive, got {budget}")

    batches: list[list[str]] = []
    current: list[str] = []
    running = 0

    for text in texts:
        cost = estimate(text)
        if current and running + cost > budget:
            batches.append(current)
            current, running = [], 0
        current.append(text)
        running += cost

    if current:
        batches.append(current)
    return batches


def batch_documents_by_token_budget(
    documents: Sequence[Sequence[str]],
    budget: int,
    estimate: Callable[[str], int] = estimate_tokens,
) -> list[list[list[str]]]:
    """Group whole documents into requests under `budget`.

    Splitting a document would embed against half its context, so an oversized one is
    sent alone and whole. Order is preserved at both levels.
    """
    if budget <= 0:
        raise ValueError(f"budget must be positive, got {budget}")

    batches: list[list[list[str]]] = []
    current: list[list[str]] = []
    running = 0

    for document in documents:
        chunks = list(document)
        cost = sum(estimate(text) for text in chunks)
        if current and running + cost > budget:
            batches.append(current)
            current, running = [], 0
        current.append(chunks)
        running += cost

    if current:
        batches.append(current)
    return batches


# Most tokens per contextualized document: ~6% under `voyage-context-4`'s 32,000
# window, since the count omits Voyage's wrapping and over the window is a 400, not
# truncation. Below `voyage.py`'s request budget, so a window fits a request.
EMBED_WINDOW_TOKENS = 30_000

# Cut a long paper by token count, or at top-level section breaks where one fits.
WINDOW_MODES = ("count", "section")


def top_level_sections(section_keys: Sequence) -> list[str | None]:
    """Each chunk's top-level section label, or None when its key is missing. Front
    matter, keyed by the shared prefix, is "".
    """
    keys = [tuple(k) if k else () for k in section_keys]
    keyed = [k for k in keys if k]
    prefix: tuple[str, ...] = ()
    if keyed:
        shortest = min(keyed, key=len)
        n = 0
        while n < len(shortest) and all(k[n] == shortest[n] for k in keyed):
            n += 1
        prefix = shortest[:n]
    return [None if not k else (k[len(prefix)] if len(k) > len(prefix) else "") for k in keys]


def window_for_embedding(
    texts: Sequence[str],
    budget: int | None = None,
    estimate: Callable[[str], int] = estimate_tokens,
    *,
    section_keys: Sequence | None = None,
) -> list[list[str]]:
    """Cut one document's chunk texts into consecutive windows that fit the model.

    Chunks across a window boundary no longer see each other, which the model's limit
    makes unavoidable. With `section_keys`, an early cut lands on a section break if
    one fits. The budget is read at call time.
    """
    budget = EMBED_WINDOW_TOKENS if budget is None else budget
    if section_keys is None:
        return batch_by_token_budget(texts, budget, estimate)
    if len(section_keys) != len(texts):
        raise ValueError(f"{len(section_keys)} section keys for {len(texts)} texts")
    if budget <= 0:
        raise ValueError(f"budget must be positive, got {budget}")

    tops = top_level_sections(section_keys)
    breaks = {
        i for i in range(1, len(texts))
        if tops[i] is not None and tops[i - 1] is not None and tops[i] != tops[i - 1]
    }
    costs = [estimate(t) for t in texts]
    windows: list[list[str]] = []
    start = 0
    while start < len(texts):
        end, running = start, 0
        while end < len(texts) and (end == start or running + costs[end] <= budget):
            running += costs[end]
            end += 1
        if end < len(texts):
            fitting = [b for b in breaks if start < b <= end]
            if fitting:
                end = max(fitting)
        windows.append(list(texts[start:end]))
        start = end
    return windows
