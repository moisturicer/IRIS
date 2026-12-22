"""An image the reader attached to a question (IR-1444, ADR-080)."""

from __future__ import annotations

import math
from dataclasses import dataclass, field

from ai.domain.figures import PATCH

#: Images one answer may look at, this question's and reopened ones together; paper Figures count apart.
MAX_ATTACHMENTS = 10

#: The runtime answers with a pin that cannot be sent images (before research-16).
UNSUPPORTED = "attachments_unsupported"
#: An id that is not the reader's own unsent image: removed, already sent, or never theirs.
UNAVAILABLE = "attachments_unavailable"


@dataclass(frozen=True)
class Attachment:
    id: str
    #: 1-based, in the order the reader attached them to their question.
    position: int
    media_type: str
    width: int
    height: int
    #: The Turn it was asked with; None for the question being answered.
    turn: int | None = None
    #: Base64. Never logged, and never written to a checkpoint: there it is empty.
    data: str = field(default="", repr=False, compare=False)

    @property
    def url(self) -> str:
        return f"data:{self.media_type};base64,{self.data}"

    @property
    def tokens(self) -> int:
        return math.ceil(self.width / PATCH) * math.ceil(self.height / PATCH)


@dataclass(frozen=True)
class Earlier:
    """The images one earlier question of the Conversation was sent with."""

    turn: int
    ids: tuple[str, ...]
