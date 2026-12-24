"""``NormalizedDocument`` to ``jsonb`` and back; round-tripping is the contract.

JSON keys are strings, so ``page_sizes`` is converted back to ``int`` keys.
Unset optional fields are omitted. ``version`` marks the format for a future
change; nothing reads it yet. Pure.
"""

from typing import Any, Mapping

from apps.ai.chunking.document import BoundingBox, DocumentElement, NormalizedDocument

FORMAT_VERSION = 1


def read_document(structure):
    """The stored structure as a document, or ``None``. Old LlamaParse reads are
    read from their structure too (IR-988)."""
    return document_from_json(structure) if structure else None


def document_to_json(document: NormalizedDocument) -> dict[str, Any]:
    out = {
        "version": FORMAT_VERSION,
        "title": document.title,
        "page_sizes": {
            str(page): [width, height] for page, (width, height) in document.page_sizes.items()
        },
        "elements": [_element_to_json(element) for element in document.elements],
    }
    if document.structure_is_authoritative:
        out["structure_is_authoritative"] = True
    if document.page_metadata:
        out["page_metadata"] = {str(page): dict(meta) for page, meta in document.page_metadata.items()}
    if document.confidence is not None:
        out["confidence"] = document.confidence
    return out


def document_from_json(data: Mapping[str, Any]) -> NormalizedDocument:
    return NormalizedDocument(
        title=data.get("title") or "",
        elements=tuple(_element_from_json(e) for e in data.get("elements") or []),
        page_sizes={
            int(page): (float(size[0]), float(size[1]))
            for page, size in (data.get("page_sizes") or {}).items()
        },
        structure_is_authoritative=data.get("structure_is_authoritative", False),
        page_metadata={int(page): meta for page, meta in (data.get("page_metadata") or {}).items()},
        confidence=data.get("confidence"),
    )


def _element_to_json(element: DocumentElement) -> dict[str, Any]:
    out: dict[str, Any] = {"kind": element.kind, "text": element.text}
    if element.level is not None:
        out["level"] = element.level
    if element.page is not None:
        out["page"] = element.page
    # `bbox` stays the wire format for one region so old documents read back;
    # `bboxes` appears only for several.
    if len(element.bboxes) == 1:
        out["bbox"] = _bbox_to_json(element.bboxes[0])
    elif element.bboxes:
        out["bboxes"] = [_bbox_to_json(b) for b in element.bboxes]
    for name in ("printed_page_number", "source_label", "ordered", "html", "description", "figure",
                 "element_id", "language", "level_source"):
        value = getattr(element, name)
        if value:
            out[name] = value
    if element.children:
        out["children"] = [_element_to_json(child) for child in element.children]
    if element.rows:
        out["rows"] = [list(row) for row in element.rows]
    return out


def _bbox_to_json(bbox: BoundingBox) -> dict[str, Any]:
    # Not the shape of a chunk's stored regions (``serialize_regions``);
    # unifying them would rewrite stored rows.
    return {
        "page": bbox.page,
        "rect": [bbox.left, bbox.top, bbox.right, bbox.bottom],
    }


def _element_from_json(data: Mapping[str, Any]) -> DocumentElement:
    bbox = data.get("bbox")
    bboxes = data.get("bboxes")
    if bboxes:
        regions = tuple(_bbox_from_json(b) for b in bboxes)
    else:
        regions = (_bbox_from_json(bbox),) if bbox else ()
    return DocumentElement(
        kind=data["kind"],
        text=data["text"],
        level=data.get("level"),
        page=data.get("page"),
        bboxes=regions,
        printed_page_number=data.get("printed_page_number"),
        source_label=data.get("source_label", ""),
        children=tuple(_element_from_json(child) for child in data.get("children", [])),
        ordered=data.get("ordered", False),
        level_source=data.get("level_source", ""),
        rows=tuple(tuple(row) for row in data.get("rows", [])),
        html=data.get("html", ""), description=data.get("description", ""),
        figure=data.get("figure", ""), element_id=data.get("element_id", ""),
        language=data.get("language", ""),
    )


def _bbox_from_json(data: Mapping[str, Any]) -> BoundingBox:
    left, top, right, bottom = data["rect"]
    return BoundingBox(
        page=data["page"], left=left, top=top, right=right, bottom=bottom
    )
