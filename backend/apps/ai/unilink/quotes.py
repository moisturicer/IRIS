"""Is this quote really in the text? Code decides, never the model (IR-1455)."""

from __future__ import annotations

import re
from typing import Optional

from apps.ai.briefs.reading import normalized

#: One or two words can be found in almost any text, so they show nothing.
MIN_WORDS = 3


def find_quote(quote: object, *sources: str) -> Optional[str]:
    """``quote`` with its spacing tidied, or ``None`` if no source contains it.

    Spacing and line breaks are ignored, as in paper briefs; every word, its
    case and its punctuation must match. Sources are checked one at a time, so
    a quote can't run from a title into its abstract.
    """
    if not isinstance(quote, str):
        return None
    wanted = normalized(quote)
    if len(wanted.split()) < MIN_WORDS:
        return None
    # Only a letter or digit can be cut off mid-word: "levels.3" still ends a sentence.
    start = r"(?<!\w)" if re.match(r"\w", wanted) else ""
    end = r"(?!\w)" if re.search(r"\w\Z", wanted) else ""
    whole_words = re.compile(f"{start}{re.escape(wanted)}{end}")
    if any(whole_words.search(normalized(source)) for source in sources):
        return wanted
    return None
