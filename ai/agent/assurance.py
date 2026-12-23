"""Deterministic checks on the AGENT's drafts (IR-728, IR-729, ADR-049 §15).

The rules of Django's research validation (`apps.ai.research.validation`, retired
in IR-957; IR-512), applied to passage handles: cited handles must be ones this run
was shown, numbers must come from cited text or tool coverage, marked
titles must be papers the run saw, quoted words must be in a passage their
own sentence cites, and completeness is never claimed from
keyword search. They catch literal mistakes, never prove a claim true.
A failing draft gets the failing items back as feedback for one repair; a
failing repair keeps only the sentences that pass on their own citations.
"""

from __future__ import annotations

import re
from decimal import Decimal
from typing import Optional

from ai.agent import pictured
from ai.agent.prompts import (
    ATTACHMENTS_REPAIR_FEEDBACK, FIGURE_REPAIR_FEEDBACK, LATEX_REPAIR_FEEDBACK, QUOTATION_REPAIR_FEEDBACK,
    REPAIR_FEEDBACK as _FEEDBACK, REPAIR_NOTE, TYPED_CHART_FEEDBACK, UNSEEN_DRAFT,
)
from ai.agent.tools import Investigation, counted
from ai.domain.answer_text import MATH, Held, in_prose, normalize_math, spans, words
from ai.research import recency
from ai.research.metadata import fold
from ai.research.tools import Count
from ai.runs.executor import Citation

CITE = re.compile(r"\[(P[0-9a-f]{20})\]")
_CITED_INSIDE = re.compile(r"[ \t]*" + CITE.pattern)
_MARKER = re.compile(r"\[\d+\]")
_NUMBER = re.compile(r"(?<![\w.])-?\d+(?:,\d{3})*(?:\.\d+)?(?!\w)")
_WORD_NUMBERS = {
    "zero": "0", "one": "1", "two": "2", "three": "3", "four": "4",
    "five": "5", "six": "6", "seven": "7", "eight": "8", "nine": "9",
    "ten": "10", "eleven": "11", "twelve": "12", "hundred": "100", "thousand": "1000",
}
_WORDS = re.compile(r"\b(" + "|".join(_WORD_NUMBERS) + r")\b", re.I)
#: A title claim: the mark the AGENT is told to use, or words after "titled" (IR-1156).
_TITLE = re.compile(r'«([^»\n]+)»|\btitled\s+(?:[“"]([^”"\n]+)[”"]|\*([^*\n]+)\*|(?![\s«])([^\n.\[]+))', re.I)
#: Words given as a source's own.
_QUOTE = re.compile(r'“([^”\n]+)”|"([^"\n]+)"')
_OMITTED = re.compile(r"\[?(?:…|\.{3})\]?")
_COMMAND = re.compile(r"\\[A-Za-z]+")
#: One private character stands for each quotation while a line is cut into sentences.
_QUOTED_FIRST, _QUOTED_MOST = 0xE000, 0x1900
_QUOTED = re.compile("[\ue000-\uf8ff]")
_INTRODUCED_TITLE = re.compile(
    r"\b(?:paper|study|thesis|record)\s+(?:(?:titled|called|named)\s+)?"
    r"([A-Z][\w'-]*(?:\s+(?:(?:of|the|for|and|in|on|with|a|to)\s+)?[A-Z][\w'-]*)+)"
)
_EXHAUSTIVE = re.compile(
    r"\b(all (?:the )?(?:papers|records|studies)|every (?:paper|record|study)|there are|exhaustive"
    r"|complete (?:list|corpus)|only \d+ (?:papers|records|studies)"
    # A search is a sample, so it is never complete or comprehensive (IR-731).
    r"|(?<!not a )(?<!not an )(?:complete|comprehensive|exhaustive) (?:literature )?search|search(?:ed|ing)? (?:all|every))\b", re.I)
_NOT = r"(?:\bnot|n['’]t|\bcannot|\bnever|\bunable to)"
#: What may stand just before a completeness phrase that the sentence denies: "not an exhaustive
#: list", "cannot say whether these are all the papers". A comma, colon or conjunction ends the denial.
_DENIED = re.compile(
    r"(?:" + _NOT + r"|\brather than|\binstead of)\s+(?:(?:be|necessarily)\s+){0,2}(?:(?:an?|the)\s+)?$"
    r"|" + _NOT + r"\s+(?:cover|read|search|check|review|include)\s+$"
    r"|" + _NOT + r"\s+(?:establish|say|confirm|tell|know|show|determine|guarantee|claim)\s+"
    r"(?:(?:an?|the)\s+|(?:whether|if|that)\s+(?:(?!\b(?:and|but|because|since|so|while)\b)[^,;:])*)$", re.I)
#: A claim that nothing matched, which a failed tool can never support (IR-731).
_ABSENCE = re.compile(
    r"\b(?:no|zero|0)\s+(?!(?:more|less|fewer)\b)(?:[\w-]+\s+){0,2}?(?:papers?|records?|stud(?:y|ies)|theses|thesis|matches|results)\b"
    r"|\bnone\b|\bnothing\b", re.I)
#: Words copied in quotation marks; a bare figure in quotation marks is still a value.
_COPIED = re.compile(r'“[^”\n]*[^\W\d_]{3}[^”\n]*”|"[^"\n]*[^\W\d_]{3}[^"\n]*"')
#: Things an answer resting on images alone may count without calling the count approximate (ADR-080 §12).
_FEW = frozenset(Decimal(n) for n in range(11))
_LINE = re.compile(r"\n+")
_SENTENCE = re.compile(r"(?<=[.!?])\s+")
#: Any run of digits in a formula's source, where `2N` and `x_1` still state 2 and 1.
_DIGITS = re.compile(r"\d+(?:\.\d+)?")
#: Numbers a formula uses as notation: a square, a cube root, a half, a percentage.
_CONSTANTS = frozenset(Decimal(n) for n in (*range(11), 100))
_BRACED = re.compile(r"\{[^{}]*\}")
_RELATION = r"(?:[=<>]|\\(?:approx|leq?|geq?|lt|gt|sim|simeq|equiv)(?![A-Za-z]))"
#: A number that is one whole side of a relation, as in `n = 5`, not the 2 of `y = 2x`.
_STATED = re.compile(
    _RELATION + r"[\s&~]*(-?\d+(?:\.\d+)?)(?![\d.]*\d)"
    r"(?=\s*(?:$|[,;.&]|\\(?:[\\,;:!% ]|q?quad|text|mathrm|end)|" + _RELATION + "))")


def numbers(text: str) -> set[Decimal]:
    values = {Decimal(m.group().replace(",", "")) for m in _NUMBER.finditer(text)}
    values.update(Decimal(_WORD_NUMBERS[m.group().lower()]) for m in _WORDS.finditer(text))
    return values


def written(text: str) -> str:
    """A draft as it is checked and delivered: formulas in the page's delimiters, and a citation
    typed inside one moved after it, since a formula cannot carry a link (IR-1437)."""
    out = []
    for kind, part, block in spans(normalize_math(text)):
        handles = CITE.findall(part) if kind == MATH else ()
        if handles:
            cites = " ".join(f"[{h}]" for h in handles)
            out.append(f"{_CITED_INSIDE.sub('', part)}{chr(10) if block else ' '}{cites}")
        else:
            out.append(part)
    return "".join(out).rstrip()


def _beside(held: Held, lines: list[str], at: int) -> set[str]:
    """The handles cited in the sentence just before the block on line `at`, and in the one just after it."""
    handles: set[str] = set()
    for others, nearest in ((range(at - 1, -1, -1), -1), (range(at + 1, len(lines)), 0)):
        line = next((lines[n] for n in others if lines[n].strip() and not held.block(lines[n])), "")
        handles.update(cited((_sentences(line) or [""])[nearest]))
    return handles


def _claimed(formula: str) -> set[Decimal]:
    """The numbers in `formula` that need a source: all but constants used as notation (IR-1437).

    A constant still needs one when it is the value stated, as in `n = 5` or `5` alone. 0 and 1
    after a relation are bounds and totals, as in `x > 0`.
    """
    inside = CITE.sub("", formula).strip().strip("$").strip()
    found = numbers(inside)
    if _DIGITS.fullmatch(inside.lstrip("-")):
        return found
    while (flat := _BRACED.sub("", inside)) != inside:
        inside = flat
    stated = {abs(Decimal(n)) for n in _STATED.findall(inside)} - {Decimal(0), Decimal(1)}
    return {n for n in found if abs(n) not in _CONSTANTS or abs(n) in stated}


class _ReadOff:
    """The numbers a sentence may give because it says it read them off a Figure (IR-1440)."""

    def __init__(self, held: Held, investigation: Investigation, remembered: dict):
        self.held = held
        self.opened = {key for seen in investigation.opened.values() for key in seen.keys} | pictured.your_keys(
            investigation.attached, investigation.reopened)
        #: What earlier answers read off each Figure, which a later one may repeat with the same words.
        self.remembered = remembered
        self.known = self.opened | set(remembered) | {
            key for seen in investigation.listed.values() for key in seen.keys}

    def unsupported(self, sentence: str, found: set) -> set[Decimal]:
        """Those of `found` this sentence does not say it read off a Figure opened now or earlier."""
        marks = pictured.read_from(self.held.restore(sentence))
        if marks & self.opened:
            return set()
        return found.difference(*(self.remembered.get(pictured.recalled(mark), ()) for mark in marks))

    def in_prose(self, body: str, supported: set) -> set[Decimal]:
        missing: set[Decimal] = set()
        for line in _LINE.split(body):
            for sentence in _SENTENCE.split(line):
                named = pictured.unnamed(words(sentence), self.known)
                missing |= self.unsupported(sentence, numbers(named) - supported)
        return missing


def _earlier_values(answers) -> tuple[set[Decimal], dict]:
    """The numbers earlier answers established, and those they only read off a Figure (IR-1440)."""
    plain: set[Decimal] = set()
    read = []
    for answer in answers:
        held = Held(answer)
        for line in _LINE.split(held.text):
            for sentence in map(held.restore, _sentences(line)):
                if pictured.read_from(sentence):
                    read.append(_MARKER.sub("", sentence))
                # What an answer said of a reader's image is no established number (IR-1444).
                elif QUALIFIER not in sentence and not pictured.names_yours(sentence):
                    plain |= numbers(sentence)
    return plain, pictured.remembered(read, numbers)


def _unsupported_in_formulas(held: Held, investigation: Investigation, supported: set,
                             read_off: Optional[_ReadOff] = None) -> set[Decimal]:
    """Numbers claimed in formulas that no source states (IR-1437).

    A formula in a sentence has the answer's citations, as the sentence's own numbers do. One on
    lines of its own has those of the sentence just before or after it.
    """
    missing: set[Decimal] = set()
    lines, anywhere = held.text.split("\n"), cited(held.text)
    for at, line in enumerate(lines):
        for sentence in _SENTENCE.split(line):
            for part in held.parts(sentence):
                if part.kind != MATH:
                    continue
                near = _beside(held, lines, at) if part.block else anywhere
                read = [investigation.passages[h] for h in near if h in investigation.passages]
                stated = {Decimal(n) for p in read for n in _DIGITS.findall(p.text)}
                stated |= {Decimal(p.page) for p in read if p.page is not None}
                left = {n for n in _claimed(part.text) if n not in supported and abs(n) not in stated}
                missing |= read_off.unsupported(sentence, left) if read_off else left
    return missing


def _masked(line: str) -> tuple[str, list[str]]:
    """`line` with one private character for each quotation, and the quotations with their marks.

    A full stop inside a quotation then ends no sentence but the one the quotation closes.
    """
    quotes: list[str] = []

    def mask(match: re.Match) -> str:
        if len(quotes) >= _QUOTED_MOST:
            return match.group()
        quotes.append(match.group())
        stop = match.group()[1:-1].rstrip()[-1:]
        return chr(_QUOTED_FIRST + len(quotes) - 1) + (stop if stop in (".", "!", "?") else "")

    return _QUOTE.sub(mask, _QUOTED.sub(" ", line)), quotes


def _own_words(text: str, *, alone: bool) -> str:
    """`text` without words copied from the reader's images: quotations in a sentence naming one (IR-1444).

    An answer resting on images `alone` has nothing else to quote, and may copy at length in a block quote.
    """
    lines = []
    for line in text.split("\n"):
        if alone:
            lines.append("" if line.lstrip().startswith(">") else _COPIED.sub("", line))
            continue
        masked, quotes = _masked(line)
        shown = []
        for sentence in _SENTENCE.split(masked):
            named = pictured.names_yours(sentence)
            for mark in _QUOTED.findall(sentence):
                quote = quotes[ord(mark) - _QUOTED_FIRST]
                sentence = sentence.replace(mark, "" if named and _COPIED.fullmatch(quote) else quote)
            shown.append(sentence)
        lines.append(" ".join(shown))
    return "\n".join(lines)


def _plain(text: str) -> str:
    """Words to compare: case, punctuation and a formula's LaTeX commands set aside."""
    return fold(_COMMAND.sub(" ", text))


def _quotes(text: str, passage: str) -> bool:
    """Whether `passage` holds the quoted words, whole and in order around any marked omission."""
    at, passage = 0, f" {_plain(passage)} "
    for piece in _OMITTED.split(text):
        wanted = _plain(piece)
        if not wanted:
            continue
        found = passage.find(f" {wanted} ", at)
        if found < 0:
            return False
        at = found + len(wanted) + 1
    return True


def _misquoted(held: Held, investigation: Investigation, names: set[str]) -> list[str]:
    """Quotations found in no passage that their own sentence cites (IR-1156).

    `names` are the titles, captions and catalogue names an answer may put in quotation marks.
    Words quoted from an image of the reader's are its own, in a sentence that names it (IR-1444).
    """
    wrong: list[str] = []
    if investigation.pictures_alone:
        return wrong
    for line in _LINE.split(held.text):
        masked, quotes = _masked(line)
        for sentence in _sentences(masked):
            marks = [quotes[ord(mark) - _QUOTED_FIRST][1:-1] for mark in _QUOTED.findall(sentence)]
            if not marks or investigation.pictures and pictured.names_yours(sentence):
                continue
            handles = {*cited(sentence), *(h for quote in marks for h in cited(quote))}
            read = [investigation.passages[h].text for h in handles if h in investigation.passages]
            for quote in marks:
                quote = held.restore(CITE.sub("", quote)).strip()
                if _plain(quote) and _plain(quote) not in names and not any(_quotes(quote, text) for text in read):
                    wrong.append(quote)
    return wrong


def cited(text: str) -> list[str]:
    """Cited passage handles in order of first appearance."""
    return list(dict.fromkeys(CITE.findall(text)))


def findings(text: str, investigation: Investigation, *, prior=(), excluded=(),
             clarification: bool = False) -> dict[str, list[str]]:
    """Each failing rule's code and the draft's own items that broke it, in order.

    `prior` Turns were checked when delivered, so their numbers count as supported. A
    `clarification` asks the reader a question, so it states no absence (IR-731).
    """
    found: dict[str, list[str]] = {}

    def fail(code, item):
        items = found.setdefault(code, [])
        if item not in items:
            items.append(item)

    handles = cited(text)
    for h in handles:
        if h not in investigation.passages:
            fail("unknown_citation", f"[{h}]")
        elif investigation.passages[h].record_id in excluded:
            fail("excluded_citation", f"[{h}]")
    # A bracket, a number or a name in code is code, and a bracket in a formula is notation (IR-1437).
    held = Held(text)
    body = CITE.sub("", held.text)
    # Passage handles are the only citation namespace.
    for label in re.findall(r"\[[^\]\n]+\]", body):
        fail("unknown_citation", held.restore(label))
    alone = investigation.pictures_alone
    if investigation.pictures:
        body = _own_words(body, alone=alone)
    kept, body = body, words(body)
    # A question answered with no repository context is general background; one whose
    # research failed is not, and its claims are still checked (IR-731).
    if not (investigation.researched or investigation.papers or investigation.counts
            or investigation.outages or investigation.pictures):
        return found
    supported = {Decimal(f) for f in investigation.figures} | (_FEW if alone else frozenset())
    # An original Turn this run recovered was checked when delivered too (IR-735).
    earlier = [*(turn.answer for turn in prior), *investigation.recovered.values()]
    read_off = None
    if investigation.visual:
        plain, remembered = _earlier_values(earlier)
        supported |= plain
        read_off = _ReadOff(held, investigation, remembered)
    else:
        for answer in earlier:
            supported |= numbers(answer)
    for _, title in investigation.papers.values():
        supported |= numbers(title)
    unsupported = _unsupported_in_formulas(held, investigation, supported, read_off)
    for handle in handles:
        passage = investigation.passages.get(handle)
        if passage is not None:
            supported |= numbers(passage.text)
            if passage.page is not None:
                supported.add(Decimal(passage.page))
    # A recorded date is allowed as a date, never its day or month as a bare number (IR-1316).
    if read_off is None:
        unsupported |= numbers(recency.without(body, investigation.dates)) - supported
    else:
        unsupported |= read_off.in_prose(recency.without(kept, investigation.dates), supported)
    for value in sorted(unsupported):
        fail("unsupported_number", format(value, "f"))
    # Area and other catalogue names an exact count used may be quoted like titles (IR-750).
    titles = {_plain(t) for t in investigation.titles() | investigation.terms}
    # So may a printed caption (IR-1440).
    titles |= {_plain(t) for seen in investigation.listed.values() if seen.caption
               for t in (seen.caption, pictured.caption_text(seen.caption))}
    # A title may hold a formula, so it is compared as written, not with the formula left out.
    for match in _TITLE.finditer(kept):
        title = held.restore(next(value for value in match.groups() if value is not None)).strip()
        if _plain(title) not in titles:
            fail("unknown_title", title)
    for match in _INTRODUCED_TITLE.finditer(body):
        if _plain(match.group(1)) not in titles:
            fail("unknown_title", match.group(1).strip())
    for quote in _misquoted(held, investigation, titles):
        # Words after "titled" are already refused as a title.
        if quote not in found.get("unknown_title", ()):
            fail("unknown_quotation", quote)
    # Keyword search is a sample of matching passages, never the whole corpus; only a
    # sentence stating an exact count's own figure may speak of a total (IR-750).
    exact = {Decimal(f) for f in investigation.exact}
    for line in _LINE.split(body.strip()):
        for sentence in _SENTENCE.split(line):
            stated = numbers(sentence) & exact
            # An answer about images alone speaks of no repository.
            if not stated and not alone:
                for match in _EXHAUSTIVE.finditer(sentence):
                    if not _DENIED.search(sentence[:match.start()]):
                        fail("completeness_overclaim", match.group())
            # A failed tool's result is unknown: only an exact zero may say nothing matched (IR-731).
            if investigation.outages and not clarification and Decimal(0) not in stated:
                for match in _ABSENCE.finditer(sentence):
                    fail("outage_absence", match.group())
    for match in re.finditer(r"\bscreened\b", body, re.I):
        fail("completeness_overclaim", match.group())
    return found


def check(text: str, investigation: Investigation, *, prior=(), excluded=()) -> tuple[str, ...]:
    """Reason codes only; none carries content."""
    return tuple(sorted(findings(text, investigation, prior=prior, excluded=excluded)))


_ITEMS = 8
_ITEM_CHARS = 80


def feedback(found: dict[str, list[str]], *, unseen: bool = False, latex: bool = False,
             figures: bool = False, quotations: bool = False, pictures: bool = False) -> str:
    """Actionable instructions for the one repair, naming the draft's own failing items."""
    lines = [f"{REPAIR_NOTE} {UNSEEN_DRAFT}" if unseen else REPAIR_NOTE]
    rules = (ATTACHMENTS_REPAIR_FEEDBACK if pictures else QUOTATION_REPAIR_FEEDBACK if quotations
             else FIGURE_REPAIR_FEEDBACK if figures else LATEX_REPAIR_FEEDBACK if latex else _FEEDBACK)
    rules = {**rules, "typed_chart": TYPED_CHART_FEEDBACK}
    if "unknown_quotation" in found and "unknown_quotation" not in rules:
        # An earlier pin keeps its text, which calls quoted words a title (IR-1156).
        found = dict(found)
        misquoted = found.pop("unknown_quotation")
        found["unknown_title"] = [*found.get("unknown_title", ()), *misquoted]
    for code in sorted(found):
        items = ", ".join(repr(item[:_ITEM_CHARS]) for item in found[code][:_ITEMS])
        lines.append("- " + rules[code].format(items=items))
    return "\n".join(lines)


_LEADING_CITES = re.compile(r"(?:\[P[0-9a-f]{20}\]\s*)+")
LIMITATION = "The sources IRIS read do not establish the rest of what was drafted, so it is left out."


#: What each tool does, in the reader's words, for the outage limitation (IR-731).
_STEPS = {
    "search": "searching passages", "open_passage": "rereading a passage", "read_page": "reading a page",
    "outline": "listing a paper's sections", "resolve_papers": "finding a named paper",
    "count_records": "counting records", "recover_turn": "rereading an earlier answer", "update_plan": "updating the research plan",
    "paper_details": "reading paper details", "list_figures": "listing a paper's figures",
    "view_figure": "opening a figure", "view_attachment": "opening an earlier image",
}


def outage_limitation(outages) -> str:
    """The fixed line a delivered answer ends with when a research step failed."""
    steps = ", ".join(_STEPS.get(name, "a research step") for name in outages)
    return (f"A research step failed while this answer was prepared ({steps}), so it covers only "
            "what could be read and is not a complete search.")


def figure_limitation(investigation: Investigation) -> str:
    """The fixed line for Figures asked for and not used, or "" (IR-1440)."""
    lines = []
    if investigation.images_withheld:
        lines.append("IRIS could not look at every figure it asked for, because there was no room left for the "
                     "image; this answer does not describe what those figures show.")
    if investigation.images_withdrawn:
        lines.append("A figure IRIS had opened stopped being available while this answer was prepared, so no "
                     "value here is read from it.")
    return " ".join(lines)


def picture_limitation(investigation: Investigation, citations) -> str:
    """The fixed lines for the reader's own images: an answer resting on them alone, and any not shown (IR-1444)."""
    lines = []
    if investigation.pictures_alone and not citations:
        several = investigation.attached + len(set(investigation.reopened)) > 1
        lines.append(f"This answer comes from the {'images' if several else 'image'} you attached, not from papers "
                     "in IRIS.")
    if investigation.attachments_withheld:
        lines.append("IRIS could not look again at every earlier image it asked for, because there was no room "
                     "left; this answer does not describe what those images show.")
    return " ".join(lines)


def _sentences(line: str) -> list[str]:
    """Sentences, each keeping citations placed after its full stop; a citation never stands alone."""
    units: list[str] = []
    for piece in _SENTENCE.split(line.strip()):
        lead = _LEADING_CITES.match(piece)
        if lead and units:
            units[-1] = f"{units[-1]} {lead.group().strip()}"
            piece = piece[lead.end():]
        if piece.strip():
            units.append(piece)
    return units


def supported_units(text: str, investigation: Investigation, *, prior=(), excluded=()) -> Optional[str]:
    """The draft's sentences that cite a passage and pass every check on their own, or None.

    Each kept sentence is supported by its own citations alone; nothing is reworded.
    """
    lines = []
    for line in _LINE.split(text.strip()):
        kept = [unit for unit in _sentences(line)
                if cited(unit) and not check(unit, investigation, prior=prior, excluded=excluded)]
        if kept:
            lines.append(" ".join(kept))
    return "\n".join(lines) if lines else None


def stated_counts(answer: str, investigation: Investigation) -> list[Count]:
    """The latest count per question whose total or group size the answer states (IR-750)."""
    # Citation handles and delivered [n] markers are not numbers the answer states.
    stated = numbers(in_prose(answer, lambda prose: _MARKER.sub("", CITE.sub("", prose))))
    latest: dict = {}
    for fact in investigation.counts:
        latest[(fact.filters, fact.group_by, fact.scope_record_id)] = fact
    return [fact for fact in latest.values() if stated & {Decimal(n) for n in fact.stated}]


def facts(answer: str, citations, investigation: Investigation) -> tuple[dict, ...]:
    """What kind of number the delivered answer rests on, kept with its Turn (IR-750).

    A stated exact count is kept with the Records it counted, so a reopen can withhold
    it once any is no longer readable. A cited keyword search is a sample, never exhaustive.
    """
    kept = []
    for fact in stated_counts(answer, investigation):
        stored = counted(fact)
        stored.pop("scope")
        kept.append({**stored, "scope_record_id": fact.scope_record_id,
                     "population": sorted(fact.population)})
    if investigation.searched and citations:
        papers = len({c.record_id for c in citations})
        kept.append({"kind": "keyword_sample", "papers": papers, "exhaustive": False})
    kept += reading_coverage(citations, investigation)
    return tuple(kept)


def reading_coverage(citations, investigation: Investigation) -> list[dict]:
    """How much of each cited Manuscript the run read, and what text cannot show (IR-733).

    Never a claim of exhaustive research, nor of a formula interpreted. Figures count as
    looked at only when the model was sent an image from that Manuscript (IR-1440).
    """
    cited_revisions = {c.revision for c in citations}
    looked_at = {seen.revision for seen in investigation.opened.values()}
    return [{
        "kind": "reading_coverage", "title": read.title, "passages": read.reading.passages,
        "read": len(read.inspected), "complete": read.complete, "pages": read.reading.pages,
        "pages_no_passage_starts_on": len(read.reading.pages_no_passage_starts_on),
        "formula_passages": read.reading.formulas, "caption_passages": read.reading.captions,
        "visual_interpretation": revision in looked_at, "exhaustive": False,
        # Read, but condensed or withheld before the answer: said only when it happened (IR-736).
        **({"not_in_context": len(read.recoverable)} if read.recoverable else {}),
    } for revision, read in investigation.readings.items() if revision in cited_revisions]


QUALIFIER = "(the sources read do not establish this)"
UNESTABLISHED = "The sources IRIS read do not establish an answer to this question."


def _claims(text: str, investigation: Investigation, *, prior=(), excluded=()) -> bool:
    """Whether `text` still fails a check, ignoring a whole number no larger than the papers read (a list count)."""
    found = dict(findings(text, investigation, prior=prior, excluded=excluded))
    listed = len(investigation.papers)
    numbers_left = [n for n in found.pop("unsupported_number", []) if not (n.isdigit() and 0 < int(n) <= listed)]
    return bool(numbers_left or found)


def qualified(text: str, investigation: Investigation, *, prior=(), excluded=()) -> str:
    """`text` whole: citations that bind to no passage are removed, and a sentence that still fails
    the checks without them (an unsupported number or title) is kept but marked as not established.

    The Markdown around the sentences is kept (IR-1280): blank lines between paragraphs, each
    line's indentation, and fenced code verbatim. Lines rejoined by single newlines read as one
    paragraph, so an answer used to reach the reader as one block. A formula on lines of its own
    is marked on the line below it, never inside it (IR-1437).
    """
    held, out = Held(text.strip()), []
    lines = held.text.split("\n")

    def fails(rule, part: str) -> bool:
        return bool(rule(held.restore(part), investigation, prior=prior, excluded=excluded))

    for at, line in enumerate(lines):
        if not line.strip():
            out.append("")
            continue
        if investigation.pictures_alone and line.lstrip().startswith(">"):
            # Copied from the reader's image (IR-1444).
            out.append(line)
            continue
        block = held.block(line)
        if block:
            out.append(line)
            if block.kind == MATH:
                beside = " ".join(f"[{h}]" for h in sorted(_beside(held, lines, at)))
                if fails(_claims, f"{beside}\n\n{line}"):
                    out += ["", QUALIFIER, ""]
            continue
        units = []
        for unit in _sentences(line):
            if not fails(check, unit):
                units.append(unit)
                continue
            cleaned = _bound(unit, investigation, excluded).strip()
            # A bad citation alone is just removed; the sentence is qualified only if it still fails.
            still = cleaned and fails(_claims, cleaned)
            units.append(f"{cleaned} {QUALIFIER}" if still else cleaned)
        kept = " ".join(u for u in units if u)
        if kept.startswith("|") and kept.endswith(f"| {QUALIFIER}"):
            # After a table row's closing pipe the mark would be a cell past the header, and dropped.
            kept = f"{kept[:-len(f'| {QUALIFIER}')].rstrip()} {QUALIFIER} |"
        if kept:
            out.append(line[:len(line) - len(line.lstrip())] + kept)
    # A line emptied of every sentence leaves at most one blank line, never a run of them.
    return held.restore(re.sub(r"\n{3,}", "\n\n", "\n".join(out))).strip()


def unmatched_note(found: dict[str, list[str]]) -> str:
    """One line naming the numbers, paper titles and quotations a delivered answer states that no passage supports."""
    items = list(found.get("unsupported_number", [])) + [
        f"\u201c{item}\u201d" for code in ("unknown_title", "unknown_quotation") for item in found.get(code, [])]
    if not items:
        return ""
    shown = ", ".join(item[:_ITEM_CHARS] for item in items[:5])
    more = f" and {len(items) - 5} more" if len(items) > 5 else ""
    return f"*The sources IRIS read do not establish: {shown}{more}.*"


_MARKER_LIKE = re.compile(r"\[(?!P[0-9a-f]{20}\])(?:\d+|P[0-9A-Za-z]*)(?:\s*[,–-]\s*\d+)*\]")


def bindable(text: str, investigation: Investigation, *, excluded=()) -> str:
    """`text` without citations that name no passage of this run or a paper the reader ruled out.

    Formulas and code are shown as written.
    """
    return in_prose(text, lambda prose: _bound(prose, investigation, excluded)).strip()


def _bound(prose: str, investigation: Investigation, excluded) -> str:
    def keep(match: re.Match) -> str:
        passage = investigation.passages.get(match.group(1))
        return match.group(0) if passage is not None and passage.record_id not in excluded else ""
    # A number or handle the model typed in brackets reads as a citation but points at nothing.
    prose = _MARKER_LIKE.sub("", CITE.sub(keep, prose))
    # A removed citation leaves no gap inside the line, nor before the punctuation that followed
    # it; a line's own indentation, which nests a list, is never touched (IR-1280).
    prose = re.sub(r"(?<=\S)[ \t]{2,}(?=\S)", " ", prose)
    return re.sub(r"(?<=\S)[ \t]+([.,;:!?])", r"\1", prose)


def deliver(text: str, investigation: Investigation) -> tuple[str, tuple[Citation, ...]]:
    """Handles become [1], [2], ... in first-appearance order, each bound to its source."""
    handles = cited(text)
    numbering = {h: n for n, h in enumerate(handles, start=1)}
    answer = CITE.sub(lambda m: f"[{numbering[m.group(1)]}]", text)
    citations = tuple(
        Citation(record_id=p.record_id, quote=p.text, page=p.page, revision=p.source.revision)
        for p in (investigation.passages[h] for h in handles)
    )
    return answer, citations
