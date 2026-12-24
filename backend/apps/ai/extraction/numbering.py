"""Outline numbering: the depth a heading's own number claims (IR-314).

Read by the evidence rules, since an extractor's heading level is unreliable.
``I``, ``V``, ``X``, ``L``, ``C``, ``D`` and ``M`` are both letters and roman
numerals, so only the sequence of headings can tell them apart. Pure.
"""

import re
from typing import Optional, Sequence

#: ``3``, ``3.2``, ``2.1.1``. The trailing ``\s+\S`` rejects ``1,000 Samples``.
DECIMAL_SECTION_NUMBER = re.compile(r"^(\d+(?:\.\d+)*)\.?\s+\S")

#: Strict form, so "MIX Design" is not a numeral. The lookahead is load-bearing:
#: every group is optional, so without it ". Foo" reads as section one.
_ROMAN_SECTION = re.compile(
    r"^(?=[MDCLXVI])"
    r"(M{0,3}(?:CM|CD|D?C{0,3})(?:XC|XL|L?X{0,3})(?:IX|IV|V?I{0,3}))[.)]\s+\S"
)

#: The separator keeps "A Contributions" unnumbered.
_LETTER_SECTION = re.compile(r"^([A-Z])[.)]\s+\S")

#: Depth of a lettered subsection with no numbered section open.
_UNPARENTED_LETTER_DEPTH = 2


def outline_depths(headings: Sequence[str]) -> list[Optional[int]]:
    """The depth each heading's numbering claims, ``None`` if it has none.

    A letter's depth is relative to the open numbered section. Known false
    positive (IR-242): "3.5 kg of Feed" reads as depth 2.
    """
    depths: list[Optional[int]] = []
    # A new numbered heading clears the letter run: subsections restart at `A.`.
    open_section_depth = 0
    last_letter: Optional[str] = None

    for heading in headings:
        text = heading.strip()

        decimal = DECIMAL_SECTION_NUMBER.match(text)
        if decimal is not None:
            depth = decimal.group(1).count(".") + 1
            open_section_depth, last_letter = depth, None
            depths.append(depth)
            continue

        letter = _LETTER_SECTION.match(text)
        roman = _ROMAN_SECTION.match(text)

        # A letter wins unless it is also a numeral, unless it continues a run.
        if letter is not None and (
            roman is None or _continues_letter_run(letter.group(1), last_letter)
        ):
            last_letter = letter.group(1)
            depths.append(
                open_section_depth + 1
                if open_section_depth
                else _UNPARENTED_LETTER_DEPTH
            )
            continue

        if roman is not None:
            open_section_depth, last_letter = 1, None
            depths.append(1)
            continue

        depths.append(None)

    return depths


def _continues_letter_run(letter: str, last_letter: Optional[str]) -> bool:
    """Whether this is the next letter in an open run.

    Checked before the roman test: ``C`` after ``B`` is a subsection, ``C``
    with no run open is section 100.
    """
    if last_letter is None:
        return False
    return ord(letter) == ord(last_letter) + 1
