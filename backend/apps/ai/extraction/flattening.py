"""The flattened string full-text search indexes, derived from the structured
document so the two cannot drift.

Do not change the cleaning rules casually: ``Record.search_vector`` indexes
text shaped by them. ``DocumentElement.text``, which is embedded, is untouched.
"""

import re

from apps.ai.chunking.document import NormalizedDocument
from apps.ai.extraction.formulas import without_formulas

# Shorter lines are page furniture.
_MIN_LINE_LENGTH = 3

_PAGE_NUMBER_LINE = re.compile(r"\d+")
_NON_INDEXABLE = re.compile(r"[^\w\s.,;:!?()\-\'\"/]")
_WHITESPACE_RUN = re.compile(r"\s+")


def flatten_for_search(document: NormalizedDocument) -> str:
    if document.structure_is_authoritative:
        return " ".join(" ".join(
            without_formulas(element.text)
            for element in document.elements
            if element.kind not in {"header", "footer", "formula"}
        ).split())
    return clean_text("\n".join(element.text for element in document.elements))


def clean_text(raw: str) -> str:
    """Normalise raw text for storage and full-text indexing."""
    kept = []
    for line in raw.splitlines():
        stripped = line.strip()
        if len(stripped) < _MIN_LINE_LENGTH:
            continue
        if _PAGE_NUMBER_LINE.fullmatch(stripped):
            continue
        kept.append(stripped)

    text = _NON_INDEXABLE.sub(" ", " ".join(kept))
    return _WHITESPACE_RUN.sub(" ", text).strip()
