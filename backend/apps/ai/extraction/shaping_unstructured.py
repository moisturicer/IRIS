"""Shape a stored Unstructured result without I/O (ADR-067 decision 8, IR-986).

Heading depth, printed page numbers and line-level citation boxes read IRIS's
own PDF evidence when it is given (IR-1057, ``evidence_rules``).
``Address`` and ``EmailAddress`` are never emitted; they stay only in the
stored raw result.
"""

import re
from collections import Counter
from dataclasses import replace
from html.parser import HTMLParser
from typing import Any, Mapping, Optional

from apps.ai.chunking.document import BoundingBox, DocumentElement, NormalizedDocument
from apps.ai.extraction.formulas import DISPLAY_FORMULA
from apps.ai.extraction import evidence_rules
from apps.ai.extraction.ports import ExtractionError
from apps.ai.extraction.shaping import CAPTION, split_formulas

# hi_res renders a US Letter page at 2125x2750 px (IR-984 spike), i.e. 250 dpi.
RENDER_DPI = 250
# A Title the layout model is less sure of than this is text. hi_res does not
# return the field (ADR-067, 2026-11-14 amendment), so it applies only when present.
TITLE_MIN_PROBABILITY = 0.5
_SCALE = 72 / RENDER_DPI
_KINDS = {
    "Title": "heading", "NarrativeText": "text", "UncategorizedText": "text",
    "FigureCaption": "text", "ListItem": "text", "Table": "table", "Image": "image",
    "Formula": "image", "CodeSnippet": "code",
    "Header": "header", "Footer": "footer", "PageNumber": "footer",
}
_PERSONAL = {"Address", "EmailAddress"}
_KNOWN = {*_KINDS, *_PERSONAL, "PageBreak", "CompositeElement"}


# Element types whose box narrows to its text lines (ADR-067 decision 5).
_LINED = {"Title", "NarrativeText", "UncategorizedText", "FigureCaption", "ListItem"}


# "Figure 5.", "Fig. 3:", "FIG. C1.", "Figure 2.A:", but not "Figure 5 shows"
# or "Fig. 4(b) is": a printed number ends with its own mark (IR-1439).
_NUMBERED = re.compile(
    r"^fig(?:ure|\.)?\s*[A-Z]?\d+(?:\.(?:\d+|[A-Z])\b)*(?:\([a-z]\)|[a-z])?\s*[.:](?=\s|$)", re.IGNORECASE,
)
# Page points between a numbered caption and its image, at most.
_CAPTION_GAP = 30.0


def shape_unstructured(raw: Any, pdf_evidence: Optional[Mapping] = None) -> NormalizedDocument:
    """Turn one stored result, and the PDF evidence beside it, into IRIS values."""
    return _shape(raw, pdf_evidence)[0]


def shaping_report(raw: Any, pdf_evidence: Optional[Mapping] = None) -> dict:
    """Which signal decided each heading, and how often line boxes matched."""
    document, outcomes = _shape(raw, pdf_evidence)
    headings = [(e.text, e.level, e.level_source) for e in document.elements if e.kind == "heading"]
    return {
        "headings": headings,
        "signals": dict(Counter(source for _, _, source in headings)),
        "line_boxes": dict(Counter(outcomes)),
        "printed_pages": sorted({e.page for e in document.elements if e.printed_page_number}),
    }


def _shape(raw, pdf_evidence):
    elements: list[DocumentElement] = []
    sizes: dict[int, tuple[float, float]] = {}
    parents: dict[str, str] = {}
    outcomes: list[str] = []
    breaks = 0
    for item in _items(raw):
        label = str(item.get("type") or "")
        if label == "CompositeElement":
            raise ExtractionError("CompositeElement: IRIS does not use Unstructured's chunking")
        if label == "PageBreak":
            breaks += 1
            continue
        metadata = item.get("metadata") or {}
        page = metadata.get("page_number") or breaks + 1
        if breaks and page <= breaks:
            raise ExtractionError(f"element on page {page} follows {breaks} page breaks")
        if label in _PERSONAL:
            continue
        if metadata.get("parent_id"):
            parents[str(item.get("element_id") or "")] = str(metadata["parent_id"])
        elements.extend(_element(item, label, metadata, page, sizes, pdf_evidence, outcomes))
    elements = evidence_rules.place_headings(
        _numbered_captions(_captions(_lists(_continued_tables(elements)))), pdf_evidence, parents)
    elements = _printed(elements, pdf_evidence, sizes)
    title = next((e.text for e in elements if e.kind == "heading" and e.level == 1), "")
    document = NormalizedDocument(
        title=title, elements=tuple(elements), page_sizes=sizes, structure_is_authoritative=True,
    )
    return document, outcomes


def _printed(elements, pdf_evidence, sizes):
    pages = {*sizes, *(e.page for e in elements if e.page)}
    count = (evidence_rules.usable(pdf_evidence) or {}).get("page_count") or 0
    printed = evidence_rules.printed_pages(elements, pdf_evidence, pages | set(range(1, count + 1)))
    return [replace(e, printed_page_number=printed[e.page]) if e.page in printed else e for e in elements]


def unmapped_types(raw: Any) -> dict[str, int]:
    """Element types shaping does not know, each kept as a paragraph."""
    return dict(Counter(
        str(item.get("type") or "") for item in _items(raw) if item.get("type") not in _KNOWN
    ))


def _items(raw):
    return raw if isinstance(raw, list) else (raw.get("elements") or [])


def _element(item, label, metadata, page, sizes, pdf_evidence, outcomes):
    languages = metadata.get("languages") or []
    text = str(item.get("text") or "")
    boxes = _boxes(metadata, page, sizes)
    if label in _LINED:
        boxes, outcome = evidence_rules.line_boxes(text, boxes, pdf_evidence)
        if outcome:
            outcomes.append(outcome)
    element = DocumentElement(
        kind=_KINDS.get(label, "paragraph"), text=text, page=page,
        bboxes=boxes, source_label=label,
        element_id=str(item.get("element_id") or ""), language=languages[0] if languages else "",
    )
    if label == "Title":
        probability = metadata.get("detection_class_prob")
        if CAPTION.match(text.strip()) or (probability is not None and probability < TITLE_MIN_PROBABILITY):
            element = replace(element, kind="text")
    elif label == "Table":
        element = _table(element, str(metadata.get("text_as_html") or ""))
    elif label in {"Image", "Formula"}:
        latex = DISPLAY_FORMULA.fullmatch(text.strip()) if label == "Formula" else None
        if latex:
            # Typed as LaTeX already, and still cropped and transcribed (IR-1102).
            return [replace(element, kind="formula", figure=element.element_id,
                            text=latex.group("dollar") or latex.group("bracket") or "")]
        # Image OCR is not a caption; Formula OCR is never the formula (ADR-067),
        # so it stays an image crop until it is transcribed.
        element = replace(element, text="", figure=element.element_id)
    return split_formulas(element)


def _lists(elements):
    """Consecutive list items form one list."""
    grouped: list[DocumentElement] = []
    for element in elements:
        if element.source_label != "ListItem":
            grouped.append(element)
            continue
        previous = grouped[-1] if grouped else None
        items = (*previous.children, element) if previous and previous.kind == "list" else (element,)
        listing = replace(
            items[0], kind="list", children=items, text="\n".join(f"- {i.text}" for i in items),
            bboxes=tuple(box for i in items for box in i.bboxes),
        )
        if len(items) > 1:
            grouped[-1] = listing
        else:
            grouped.append(listing)
    return grouped


def _captions(elements):
    """A FigureCaption beside an Image on its page becomes that Image's text."""
    bound: list[DocumentElement] = []
    index = 0
    while index < len(elements):
        pair = elements[index:index + 2]
        if len(pair) == 2 and _binds(*pair):
            bound.append(_bound(*pair))
            index += 2
        elif len(pair) == 2 and _binds(*reversed(pair)):
            bound.append(_bound(*reversed(pair)))
            index += 2
        else:
            bound.append(elements[index])
            index += 1
    return bound


def _bound(image, caption):
    """The caption's box comes first, so a citation highlights the caption."""
    return replace(image, text=caption.text, bboxes=caption.bboxes + image.bboxes)


def _binds(image, caption):
    return (
        image is not None and caption is not None and image.source_label == "Image"
        and image.kind == "image" and not image.text
        and caption.source_label == "FigureCaption" and caption.page == image.page
    )


def _numbered_captions(elements):
    """A numbered caption the layout model called text becomes the caption of the
    one image it sits against (IR-1439). A caption with two candidates, an image
    with two captions, and one of several stacked panels are left alone."""
    images = [i for i, e in enumerate(elements)
              if e.source_label == "Image" and e.kind == "image" and not _NUMBERED.match(e.text)]
    claims: dict[int, list[int]] = {}
    for index, element in enumerate(elements):
        if element.kind == "text" and _NUMBERED.match(element.text):
            near = [i for i in images if _against(element, elements[i])]
            if len(near) == 1:
                claims.setdefault(near[0], []).append(index)
    bound = {
        image: captions[0] for image, captions in claims.items()
        if len(captions) == 1 and not elements[image].text
        and not any(_against(elements[i], elements[image]) for i in images if i != image)
    }
    taken = set(bound.values())
    return [_bound(e, elements[bound[i]]) if i in bound else e
            for i, e in enumerate(elements) if i not in taken]


def _against(element, image):
    """Directly above or below the image, within ``_CAPTION_GAP``. An element whose
    middle is inside the image's box is part of the picture."""
    if element.page != image.page or not element.bboxes or not image.bboxes:
        return False
    box = image.bboxes[-1]  # a bound caption's boxes come first
    left, right = min(b.left for b in element.bboxes), max(b.right for b in element.bboxes)
    top, bottom = min(b.top for b in element.bboxes), max(b.bottom for b in element.bboxes)
    return (left < box.right and right > box.left
            and not box.top <= (top + bottom) / 2 <= box.bottom
            and max(top - box.bottom, box.top - bottom) <= _CAPTION_GAP)


def _continued_tables(elements):
    """Join a table that opens a page onto the table that ended the page before
    when their column counts match: hi_res splits tables at page breaks (IR-1101)."""
    joined: list[DocumentElement] = []
    last = None  # index in ``joined`` of the last body element
    for element in elements:
        previous = joined[last] if last is not None else None
        if (element.kind == "table" and previous is not None and previous.kind == "table"
                and element.page == (previous.page or 0) + 1 and _columns(element) == _columns(previous) > 0):
            rows = previous.rows + element.rows
            joined[last] = replace(
                previous, rows=rows, bboxes=previous.bboxes + element.bboxes,
                html=(previous.html or "") + (element.html or ""),
                text="\n".join(" | ".join(row) for row in rows),
            )
            continue
        joined.append(element)
        if element.kind not in {"header", "footer"}:
            last = len(joined) - 1
    return joined


def _columns(table):
    return len(table.rows[0]) if table.rows and all(len(r) == len(table.rows[0]) for r in table.rows) else 0


def _table(element, html):
    """Rows from the table's HTML; split tables are joined by ``_continued_tables``."""
    if not html:
        return element
    parser = _TableRows()
    parser.feed(html)
    rows = tuple(tuple(row) for row in parser.rows if row)
    return replace(element, rows=rows, html=html, text="\n".join(" | ".join(row) for row in rows))


class _TableRows(HTMLParser):
    """Cell text per ``<tr>``; a colspan pads with empty cells to keep columns."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.rows: list[list[str]] = []
        self._cell: Optional[list[str]] = None
        self._span = 1

    def handle_starttag(self, tag, attrs):
        if tag == "tr":
            self.rows.append([])
        elif tag in {"td", "th"} and self.rows:
            self._cell = []
            try:
                self._span = max(1, int(dict(attrs).get("colspan") or 1))
            except ValueError:
                self._span = 1

    def handle_endtag(self, tag):
        if tag in {"td", "th"} and self._cell is not None:
            self.rows[-1].extend([" ".join("".join(self._cell).split())] + [""] * (self._span - 1))
            self._cell = None

    def handle_data(self, data):
        if self._cell is not None:
            self._cell.append(data)


def element_boxes(metadata: Mapping, page: int) -> tuple[BoundingBox, ...]:
    """One raw element's boxes in top-left page points."""
    return _boxes(metadata, page, {})


def _boxes(metadata, page, sizes):
    """Pixel corners to top-left page points, clamped to the page."""
    coordinates = metadata.get("coordinates")
    if not coordinates:
        return ()
    if isinstance(coordinates, Mapping):
        coordinates = [dict(coordinates, page_number=page)]
    boxes = []
    for region in coordinates:
        if region.get("system", "PixelSpace") != "PixelSpace":
            raise ExtractionError(f"unsupported coordinate system {region.get('system')}")
        number = int(region.get("page_number") or page)
        width = float(region["layout_width"]) * _SCALE
        height = float(region["layout_height"]) * _SCALE
        sizes.setdefault(number, (round(width, 3), round(height, 3)))
        xs = [float(x) * _SCALE for x, _ in region["points"]]
        ys = [float(y) * _SCALE for _, y in region["points"]]
        boxes.append(BoundingBox(
            page=number, left=max(0.0, min(xs)), top=max(0.0, min(ys)),
            right=min(width, max(xs)), bottom=min(height, max(ys)),
        ))
    return tuple(boxes)
