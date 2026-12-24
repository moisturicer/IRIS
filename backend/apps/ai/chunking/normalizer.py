"""The normalizer: drops running headers, footers and excluded sections.

It drops elements and never rewrites a string, so survivors keep their
provenance.
"""

import re
from dataclasses import replace

from .document import (
    HEADING,
    PAGE_FOOTER,
    PAGE_HEADER,
    DocumentElement,
    NormalizedDocument,
)
from .values import ChunkingOptions


def normalize(document: NormalizedDocument, options: ChunkingOptions) -> NormalizedDocument:
    """Return a cleaned copy of ``document``."""
    elements = list(document.elements)
    if document.structure_is_authoritative:
        return replace(document, elements=tuple(_drop_excluded_sections(
            [e for e in elements if e.kind not in {"header", "footer"}], options.exclude_sections,
        )))
    elements = _drop_running_headers_and_footers(elements)
    elements = _drop_excluded_sections(elements, options.exclude_sections)

    return NormalizedDocument(
        title=document.title,
        elements=tuple(elements),
        page_sizes=document.page_sizes,
    )


def _drop_running_headers_and_footers(
    elements: list[DocumentElement],
) -> list[DocumentElement]:
    return [e for e in elements if e.kind not in (PAGE_HEADER, PAGE_FOOTER)]


# A heading's leading section number ("5. ", "2.1.1 "), stripped before an
# exclusion name is compared. The trailing \s+ keeps real titles safe.
_SECTION_NUMBER_PREFIX = re.compile(r"^\d+(?:\.\d+)*\.?\s+")

# Edge punctuation a heading may carry that its name does not.
_HEADING_PUNCTUATION = ".:;-–—"


def _comparable_heading(text: str) -> str:
    """A heading in the form an exclusion name is written in.

    Comparison stays exact: a substring rule would also drop "Reference
    Architecture", and losing a real section is worse (IR-244).
    """
    without_number = _SECTION_NUMBER_PREFIX.sub("", text.strip())
    trimmed = without_number.strip().strip(_HEADING_PUNCTUATION).strip()
    return " ".join(trimmed.split()).lower()


def _drop_excluded_sections(
    elements: list[DocumentElement], exclude_sections: tuple[str, ...]
) -> list[DocumentElement]:
    """Drop each named section, and everything under it up to the next heading."""
    if not exclude_sections:
        return elements

    excluded = {_comparable_heading(name) for name in exclude_sections}
    excluded.discard("")
    if not excluded:
        return elements

    result: list[DocumentElement] = []
    dropping = False
    for element in elements:
        if element.kind == HEADING:
            dropping = _comparable_heading(element.text) in excluded
        if not dropping:
            result.append(element)
    return result
