"""A model that answers from a script, so nothing is sent or paid for."""

from __future__ import annotations

import json

from apps.ai.providers.ports import LLMProvider


class ScriptedModel(LLMProvider):
    """Gives ``replies`` in order: a dict is sent as JSON, an exception is raised."""

    def __init__(self, *replies) -> None:
        self._replies = list(replies)
        self.calls: list[tuple[str, str]] = []

    def generate(self, system: str, user: str) -> str:
        self.calls.append((system, user))
        if not self._replies:
            raise AssertionError("the model was asked more often than the test expected")
        reply = self._replies.pop(0)
        if isinstance(reply, BaseException):
            raise reply
        return reply if isinstance(reply, str) else json.dumps(reply)
