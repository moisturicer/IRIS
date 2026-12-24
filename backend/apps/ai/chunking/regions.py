"""A chunk's citation regions, built one way for every strategy."""

from typing import Iterable

from .document import BoundingBox, DocumentElement


def dedupe_regions(boxes: Iterable[BoundingBox]) -> tuple[BoundingBox, ...]:
    """``boxes`` in reading order, with repeats removed.

    Without this a hard-split element or a repeated table header would stack
    identical boxes on the citation overlay.
    """
    seen: set[BoundingBox] = set()
    result: list[BoundingBox] = []
    for box in boxes:
        if box in seen:
            continue
        seen.add(box)
        result.append(box)
    return tuple(result)


def regions_for(elements: Iterable[DocumentElement]) -> tuple[BoundingBox, ...]:
    return dedupe_regions(box for element in elements for box in element.bboxes)
