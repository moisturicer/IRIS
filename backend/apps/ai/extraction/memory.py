"""An in-memory Extractor for tests (IR-838).

A callable result decides per call. ``leaves_campus=True`` stands in for an
off-campus vendor: gated, admitted and reporting ``usage``.
"""

from typing import Any, Callable, Mapping, Optional, Union

from apps.ai.chunking.document import NormalizedDocument

from .ports import EmptyExtraction, ExtractedDocument, Provenance, Usage

Answer = Union[NormalizedDocument, BaseException]
Answers = Union[Answer, Callable[[bytes, str], Answer]]

PROVENANCE = Provenance(name="memory", version="1")


class InMemoryExtractor:
    model = "memory"

    def __init__(
        self,
        result: Answers,
        *,
        provenance: Provenance = PROVENANCE,
        timeout_seconds: float = 60,
        failed_pages: tuple[int, ...] = (),
        leaves_campus: bool = False,
        usage: Optional[Usage] = None,
        account: str = "memory-account",
        raw: Optional[Mapping[str, Any]] = None,
    ):
        self._result = result
        self._provenance = provenance
        self._failed_pages = failed_pages
        self.leaves_campus = leaves_campus
        self._usage = usage
        self.account = account
        self.timeout_seconds = timeout_seconds
        self._raw = dict(raw or {})
        self.calls: list[tuple[bytes, str]] = []

    def extract(self, pdf_bytes: bytes, *, filename: str) -> ExtractedDocument:
        self.calls.append((pdf_bytes, filename))
        outcome = self._result(pdf_bytes, filename) if callable(self._result) else self._result
        if isinstance(outcome, BaseException):
            raise outcome
        if not outcome.elements:
            raise EmptyExtraction(f"no extractable content for {filename!r}")
        return ExtractedDocument(document=outcome, provenance=self._provenance,
                                 failed_pages=self._failed_pages, usage=self._usage, raw=self._raw)
