"""The document the chunker consumes.

IRIS owns this type: the chunker never imports a vendor model, so swapping
extractors changes only an adapter.
"""

from dataclasses import dataclass, field
from typing import Mapping, Optional

# A kind outside this set is carried through, not rejected.
HEADING = "heading"
PARAGRAPH = "paragraph"
TABLE_ROW = "table_row"
TABLE_HEADER = "table_header"
LIST_ITEM = "list_item"
CAPTION = "caption"
FORMULA = "formula"
IMAGE = "image"

# Docling's header and footer labels, still in structures stored before IR-843.
PAGE_HEADER = "page_header"
PAGE_FOOTER = "page_footer"


@dataclass(frozen=True)
class BoundingBox:
    """One highlightable region, in PDF points from the top left (as the viewer uses)."""

    page: int
    left: float
    top: float
    right: float
    bottom: float

    @property
    def is_degenerate(self) -> bool:
        """A zero-area rect. Stored as a sentinel rather than drawn."""
        return self.right <= self.left or self.bottom <= self.top


@dataclass(frozen=True)
class DocumentElement:
    """One structural element of a document, with where it came from.

    ``bboxes`` is a tuple because one element can span a page break, and a
    single box would cut the highlight there.
    """

    kind: str
    text: str
    level: Optional[int] = None
    page: Optional[int] = None
    bboxes: tuple[BoundingBox, ...] = ()
    printed_page_number: Optional[str] = None
    source_label: str = ""
    children: tuple["DocumentElement", ...] = ()
    ordered: bool = False
    rows: tuple[tuple[str, ...], ...] = ()
    html: str = ""
    # Retrieval only. A Figure's printed caption stays in text (ADR-056 §10).
    description: str = ""
    # The Extractor's image name, joining a Figure element to its stored image.
    figure: str = ""
    # The Extractor's own element id and detected language (IR-986).
    element_id: str = ""
    language: str = ""
    # Which signal decided a heading's level (IR-1057).
    level_source: str = ""

    def __post_init__(self) -> None:
        if not isinstance(self.bboxes, tuple):
            object.__setattr__(self, "bboxes", tuple(self.bboxes))

    @property
    def bbox(self) -> Optional[BoundingBox]:
        """The first region, on ``page``."""
        return self.bboxes[0] if self.bboxes else None

    @property
    def is_heading(self) -> bool:
        return self.kind == HEADING


@dataclass(frozen=True)
class NormalizedDocument:
    """A document ready to be chunked: cleaned, structured, in reading order."""

    title: str
    elements: tuple[DocumentElement, ...] = ()
    page_sizes: Mapping[int, tuple[float, float]] = field(default_factory=dict)
    # Authoritative labels need no legacy heading/furniture repairs (IR-840).
    structure_is_authoritative: bool = False
    page_metadata: Mapping[int, Mapping] = field(default_factory=dict)
    confidence: Optional[float] = None

    def __post_init__(self) -> None:
        if not isinstance(self.elements, tuple):
            object.__setattr__(self, "elements", tuple(self.elements))
