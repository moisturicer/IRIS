"""Defending the text channel against leaked reasoning.

Some vendors emit `<think>...</think>` in the content channel even with reasoning
hidden. `ThinkTagFilter` reclassifies it before it is stored or scanned for
citation markers, streaming-safe across chunk splits.
"""

from __future__ import annotations

_OPEN = "<think>"
_CLOSE = "</think>"


def _held_back_suffix(buffer: str, tag: str) -> str:
    """The longest suffix of `buffer` that could still grow into `tag`, checked longest
    first.
    """
    limit = min(len(buffer), len(tag) - 1)
    for length in range(limit, 0, -1):
        suffix = buffer[-length:]
        if tag.startswith(suffix):
            return suffix
    return ""


class ThinkTagFilter:
    """Splits streamed text into `(text, reasoning)` on `<think>` tags."""

    def __init__(self) -> None:
        self._buffer = ""
        self._in_think = False

    def feed(self, chunk: str) -> tuple[str, str]:
        """Classify one chunk; anything that may still become a tag stays buffered."""
        self._buffer += chunk
        text_parts: list[str] = []
        reasoning_parts: list[str] = []

        while True:
            tag = _CLOSE if self._in_think else _OPEN
            index = self._buffer.find(tag)
            if index == -1:
                held = _held_back_suffix(self._buffer, tag)
                released = self._buffer[: len(self._buffer) - len(held)]
                self._buffer = held
                (reasoning_parts if self._in_think else text_parts).append(released)
                break

            before, self._buffer = self._buffer[:index], self._buffer[index + len(tag):]
            (reasoning_parts if self._in_think else text_parts).append(before)
            self._in_think = not self._in_think

        return "".join(text_parts), "".join(reasoning_parts)

    def flush(self) -> tuple[str, str]:
        """Whatever is held back once the stream ends. An unclosed `<think>` stays reasoning."""
        remaining, self._buffer = self._buffer, ""
        if self._in_think:
            return "", remaining
        return remaining, ""


def without_leaked_reasoning(raw: str) -> str:
    """``raw`` with any `<think>` span removed, for a reply that did not stream.

    The reasoning is discarded: an overview is not a Turn.
    """
    leak_filter = ThinkTagFilter()
    text, _ = leak_filter.feed(raw)
    tail, _ = leak_filter.flush()
    return text + tail
