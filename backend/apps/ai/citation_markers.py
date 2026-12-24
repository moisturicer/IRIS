"""The grammar of a citation marker, shared by the parser and the vendor dialects so
a change reaches both.

The brackets are wider than the prompt asks: `openai/gpt-oss-120b` answers with
`【1】`. Three balanced alternatives, so `[1】` does not match. `SUFFIX` allows a
trailing `†L1-L5`; it excludes every bracket and is bounded, because otherwise an
unclosed marker swallows prose up to the next close.
"""

from __future__ import annotations

import re

# One number, or several separated by commas.
NUMBERS = r"\d+(?:\s*,\s*\d+)*"

#: What a marker may carry between its number and its closing bracket.
SUFFIX = r"[^\[\]【】［］]{0,64}"

#: Inline markers: `[1]`, `【1】`, `［1］`, with or without a suffix.
MARKER = re.compile(
    rf"\[\s*({NUMBERS})\s*{SUFFIX}\]"
    rf"|【\s*({NUMBERS})\s*{SUFFIX}】"
    rf"|［\s*({NUMBERS})\s*{SUFFIX}］"
)


#: What may lead a page marker: `p.`, `pp.`, `pg.`, `page` or `pages`.
PAGE_PREFIX = r"(?:pages?|pg|pp?)\.?\s*"

# Pages or ranges: `3`, `3, 5`, `3-5`.
PAGES = r"\d+(?:\s*[-–]\s*\d+)?(?:\s*,\s*\d+(?:\s*[-–]\s*\d+)?)*"

#: A wider range is not a citation of each page; only its first is kept.
MAX_PAGE_RANGE = 10

# Page markers, the AI Overview's form. `MARKER` does not match these, so chat
# citations stay chunk-level.
PAGE_MARKER = re.compile(
    rf"\[\s*{PAGE_PREFIX}({PAGES})\s*{SUFFIX}\]"
    rf"|【\s*{PAGE_PREFIX}({PAGES})\s*{SUFFIX}】"
    rf"|［\s*{PAGE_PREFIX}({PAGES})\s*{SUFFIX}］",
    re.IGNORECASE,
)


def numbers_in(match: re.Match) -> list[int]:
    """The source numbers one `MARKER` match names."""
    digits = next(group for group in match.groups() if group is not None)
    return [int(n) for n in digits.replace(" ", "").split(",") if n]


def pages_in(match: re.Match) -> list[int]:
    """The pages one `PAGE_MARKER` (or `MARKER`) match names, ranges expanded."""
    digits = next(group for group in match.groups() if group is not None)
    pages: list[int] = []
    for part in re.split(r"\s*,\s*", digits.strip()):
        ends = [int(n) for n in re.split(r"\s*[-–]\s*", part)]
        start, end = ends[0], ends[-1]
        if not start <= end <= start + MAX_PAGE_RANGE:
            end = start
        pages.extend(range(start, end + 1))
    return pages
