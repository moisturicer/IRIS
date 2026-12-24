"""Structured extraction (ADR-056): from an uploaded PDF to the
``NormalizedDocument`` the chunker consumes and the search string derived from
it. Pure apart from the vendor clients and ``selection``."""

from .flattening import flatten_for_search
from .hashing import extraction_hash
from .memory import InMemoryExtractor
from .pages import page_report
from .ports import (
    DocumentRejected,
    EmptyExtraction,
    ExtractedDocument,
    ExtractionError,
    ExtractorUnavailable,
    Failure,
    FigureImage,
    Provenance,
    StructuredExtractor,
    Usage,
    classify,
)
from .serialization import document_from_json, document_to_json, read_document

__all__ = [
    "StructuredExtractor",
    "ExtractedDocument",
    "ExtractionError",
    "ExtractorUnavailable",
    "EmptyExtraction",
    "DocumentRejected",
    "Failure",
    "classify",
    "Provenance",
    "Usage",
    "FigureImage",
    "current_extractor",
    "use_extractor",
    "verify_extraction_configuration",
    "InMemoryExtractor",
    "document_to_json",
    "document_from_json",
    "read_document",
    "flatten_for_search",
    "extraction_hash",
    "page_report",
]


def __getattr__(name):
    # Pure consumers do not need Django's selection/configuration boundary.
    if name in {'current_extractor', 'use_extractor', 'verify_extraction_configuration'}:
        from importlib import import_module
        return getattr(import_module('.selection', __name__), name)
    raise AttributeError(name)
