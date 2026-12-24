"""Wire shapes for the AI gateway.

Never import Django here: it is not installed in this service, and a model would be a
second path to the database Django owns (ADR-014 precondition 4).
"""

from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional, Union  # noqa: F401  (used by schemas below)

from pydantic import BaseModel, Field


class DOCUMENT_STATUS(str, Enum):
    """Plain enum, not django TextChoices -- see the module docstring."""

    PENDING = "pending"
    UPLOADED = "uploaded"
    PROCESSING = "processing"
    FAILED = "failed"


class AskRequest(BaseModel):
    """A question put to the gateway by Django -- never by a browser."""

    query: str = Field(min_length=1)


class AskResponse(BaseModel):
    query: str
    answer: str
    #: Always present, though empty: an answer never hides that it has no sources (ADR-008).
    sources: List[str] = []


class EmbedRequest(BaseModel):
    record_id: str
    text: str = Field(min_length=1)


class EmbedResponse(BaseModel):
    record_id: str
    dimensions: int
    success: bool


class DocumentResponse(BaseModel):
    id: str
    filename: str
    status: str = DOCUMENT_STATUS.PENDING.value
    content_type: str 
    file_size: int = 0
    page_count: int = 0
    created_at: datetime

class ChunkBboxResponse(BaseModel):
    page: int
    bbox: List[float]

class ChunkDocItemResponse(BaseModel):
    self_ref: str
    label: str

class DocChunkResponse(BaseModel):
    """Canonical doc chunk — wire shape consumed by features/chunks on the front."""
    id: str
    doc_id: str
    sequence: int
    text: str
    headings: List[str] = []
    source_page: int
    token_count: int
    bboxes: List[ChunkBboxResponse] = []
    doc_items: List[ChunkDocItemResponse] = []
    created_at: datetime
    updated_at: datetime

class SearchResultItem(BaseModel):
    """A single search result with content and metadata."""
    doc_id: str
    filename: str
    content: str
    chunk_index: int
    page_number: int
    score: float
    headings: List[str] = []
    highlights: List[str] = []

class SearchResponse(BaseModel):
    query: str
    results: List[SearchResultItem]
