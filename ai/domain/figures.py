"""An image of a paper's Figure on its way to the answering model (IR-1440)."""

from __future__ import annotations

import math
from dataclasses import dataclass, field

#: The model reads an image as 28 px squares, one token each.
PATCH = 28


@dataclass(frozen=True)
class Image:
    record_id: int
    figure_id: int
    media_type: str
    width: int
    height: int
    #: Base64. Never logged, and never written to a checkpoint: there it is empty.
    data: str = field(default="", repr=False, compare=False)

    @property
    def ref(self) -> tuple[int, int]:
        return (self.record_id, self.figure_id)

    @property
    def url(self) -> str:
        return f"data:{self.media_type};base64,{self.data}"

    @property
    def tokens(self) -> int:
        return math.ceil(self.width / PATCH) * math.ceil(self.height / PATCH)
