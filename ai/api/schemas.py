"""Wire shapes for the AI gateway.

Never import Django here: it is not installed in this service, and a model would be a
second path to the database Django owns (ADR-014 precondition 4).
"""

from typing import List

from pydantic import BaseModel, Field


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
