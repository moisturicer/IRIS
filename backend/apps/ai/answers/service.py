"""Generating a cited text from passages, for the AI Overview and paper briefs.

The disclosure gate runs before the prompt is built, never over the answer: an
LLM call always leaves the deployment (ADR-015). A vendor failure is never a
fabricated answer (ADR-008): the state is explicit and sources are still returned.
"""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING, Callable, Optional, Sequence

from apps.ai.providers.openai_compatible import LLMUnavailable
from apps.ai.resilience.circuit import CircuitOpen
from apps.ai.providers.ports import LLMProvider
from apps.ai.retrieval.ports import RetrievedChunk

if TYPE_CHECKING:
    pass


from .citations import (
    SYSTEM_PROMPT,
    images_in,
    parse_citations,
    unresolved_marker_candidates,
)
from .reasoning import without_leaked_reasoning

logger = logging.getLogger(__name__)


# What the model is told to say when the sources do not cover the question.
NO_ANSWER_HINT = "the sources do not"


def model_that_answered(llm: LLMProvider) -> Optional[str]:
    """``last_model_used`` first: it names the fallback that actually ran."""
    return getattr(llm, "last_model_used", None) or getattr(llm, "model", None)


def generate_cited(
    llm: LLMProvider,
    user_prompt: str,
    sources: Sequence[RetrievedChunk],
    *,
    system: str = SYSTEM_PROMPT,
    parse: Callable = parse_citations,
) -> Optional[tuple[str, tuple]]:
    """One non-streaming completion, cited against ``sources``.

    ``None`` when the model was unreachable or wrote nothing (ADR-008).
    ``system`` and ``parse`` let the overview cite pages (IR-434).
    """
    try:
        raw = llm.generate(system=system, user=user_prompt)
    except (LLMUnavailable, CircuitOpen) as exc:
        logger.warning("answer generation unavailable: %s", exc)
        return None

    raw = without_leaked_reasoning(raw)
    if not raw.strip():
        logger.warning("answer generation produced no text")
        return None

    text, citations = parse(raw, sources)
    _warn_if_citations_went_missing(raw, text, citations)
    _warn_if_images_were_stripped(raw)
    return text, citations


def _warn_if_images_were_stripped(raw: str) -> None:
    images = images_in(raw)
    if images:
        logger.warning(
            "answer contained %d image(s), which were stripped -- IRIS supplies "
            "no image addresses, so these were invented: %s",
            len(images),
            list(images[:5]),
        )


def _warn_if_citations_went_missing(raw: str, text: str, citations: Sequence) -> None:
    """Log when an answer that should have cited did not: a new marker format otherwise
    fails silently, with the raw marker in the reader's text.

    The trigger is a real answer with no resolved citation that is not
    `NO_ANSWER_HINT`; the loose candidate match only says what to look at.
    """
    if citations or NO_ANSWER_HINT in text.lower():
        return

    candidates = unresolved_marker_candidates(raw)
    if candidates:
        logger.warning(
            "answer cited nothing, but %d citation-shaped marker(s) did not "
            "parse -- the model may have drifted to an unsupported format: %s",
            len(candidates),
            list(candidates[:5]),
        )
    else:
        logger.warning(
            "answer cited nothing and no citation-shaped markers were found, "
            "though sources were supplied and the answer does not decline"
        )
