"""Which of an answer's tables the page may draw as a chart (IR-1449, ADR-049).

The AGENT writes an ordinary table. Code reads it back from the delivered
answer and keeps it as a chart only when every value is in a passage its own
row cites, and that passage names the row. Anything unclear stays a table.
A passage stating several values can still pass two swapped ones.
"""

from __future__ import annotations

import re
from decimal import Decimal
from typing import NamedTuple, Optional, Sequence

from ai.domain.answer_text import CODE, Held
from ai.research.metadata import fold

KIND = "stated_values"
MOST_CHARTS = 2
MOST_COLUMNS = 3
ROWS = range(2, 13)
FEWEST_VALUES = 3
_LABEL_CHARS = 120

#: Written alone above a table when the reader asked for the chart without it.
CHART_ONLY = "<!-- chart only -->"
_CHART_ONLY = re.compile(r"[ \t]*<!--[ \t]*chart only[ \t]*-->[ \t]*", re.I)
NOT_DRAWN = "IRIS shows these values as a table, because it could not check them well enough to draw only a chart."

_DIVIDER = re.compile(r" {0,3}\|?[ \t]*:?-+:?[ \t]*(?:\|[ \t]*:?-+:?[ \t]*)*\|?[ \t]*")
_PIPE = re.compile(r"(?<!\\)\|")
_CITED = re.compile(r"\[(\d+)\]")
_EMPHASIS = re.compile(r"\*+|(?<!\w)_+|_+(?!\w)|~~")
_LATEX = ((r"\\times(?![A-Za-z])", "×"), (r"\\mu(?![A-Za-z])", "μ"), (r"\\%", "%"), (r"\\[,;: ]", " "),
          (r"\\(?:text|mathrm)\{([^{}]*)\}", r"\1"), (r"\$|\\[()]", ""))

_DIGITS = r"(?:\d{1,3}(?:,\d{3})+(?![\d,])|\d+)(?:\.\d+)?"
_UNIT = r"(?:[^\W\d_]|[%‰×°])[^\s\d|]*"
_VALUE = re.compile(rf"([-−+]?)({_DIGITS})\s*({_UNIT})?")
#: A number in a passage, whatever unit is attached. The 4 of "GPT-4" and the 2 of "Qwen2" are names.
_STATED = re.compile(rf"(?<![\w.,])(?<![A-Za-z]-)((?:(?<![\w)])[-−])?)({_DIGITS})(?!\d|\.\d)(?:[ \t]?({_UNIT}))?")
_HEADED = re.compile(r"[(\[]\s*([^()\[\]]+?)\s*[)\]]\s*$|,\s*(\S+)\s*$")

_SAME = {"x": "×", "times": "×", "percent": "%", "sec": "s", "secs": "s", "second": "s", "seconds": "s",
         "millisecond": "ms", "milliseconds": "ms", "us": "μs", "µs": "μs", "microseconds": "μs",
         "nanoseconds": "ns", "minute": "min", "minutes": "min", "mins": "min", "hr": "h", "hrs": "h",
         "hour": "h", "hours": "h"}
_UNITS = frozenset({*_SAME.values(), *(
    "ps ns days B KB MB GB TB PB KiB MiB GiB TiB bit bits bytes Kbps Mbps Gbps MB/s GB/s TB/s ng μg mg g kg nm μm mm "
    "cm m km °C °F K mV V kV mA A mW W kW MW J kJ MJ Wh kWh Hz kHz MHz GHz dB fps FPS mL L ppm ppb Pa kPa MPa pp "
    "tokens/s").split()})
#: Column names that say nothing about what is measured, so no unit can be assumed shared.
_NAMELESS = frozenset("value values result results number numbers amount figure figures reported value "
                      "reported result finding".split())
_LINKING = frozenset("a an and at by compared for from in of on or over per than the to versus vs with".split())


class Table(NamedTuple):
    line: int
    header: list
    rows: list


class Cell(NamedTuple):
    text: str
    citations: list


class Value(NamedTuple):
    number: Decimal
    shown: str
    unit: Optional[str]


def _cells(held: Held, line: str) -> list[Cell]:
    parts = _PIPE.split(line.strip())
    parts = parts[1:] if not parts[0].strip() else parts
    parts = parts[:-1] if parts and not parts[-1].strip() else parts
    return [_cell(held, part) for part in parts]


def _cell(held: Held, raw: str) -> Cell:
    citations = [int(n) for n in _CITED.findall(raw)]
    text = _EMPHASIS.sub("", _CITED.sub("", raw)).replace("\\|", "|")
    for part in held.parts(raw):
        plain = part.text.strip("`") if part.kind == CODE else part.text
        if part.kind != CODE:
            for pattern, shown in _LATEX:
                plain = re.sub(pattern, shown, plain)
        text = text.replace(next(char for char in text if held.parts(char)), plain, 1)
    return Cell(" ".join(text.split()), citations)


def _tables(held: Held) -> list[Table]:
    """The answer's own tables: not those in code, a list or a quotation."""
    lines, found, at = held.text.split("\n"), [], 1
    while at < len(lines):
        header = lines[at - 1]
        if not (_PIPE.search(header) and "|" in lines[at] and _DIVIDER.fullmatch(lines[at])
                and len(header) - len(header.lstrip()) < 4):
            at += 1
            continue
        columns = _cells(held, header)
        end = at + 1
        while end < len(lines) and _PIPE.search(lines[end]):
            end += 1
        if len(columns) == len(_cells(held, lines[at])):
            found.append(Table(at - 1, columns, [_cells(held, line) for line in lines[at + 1:end]]))
        at = end + 1
    return found


def unmarked(text: str) -> tuple[str, frozenset[int]]:
    """`text` without the chart-only mark, and the positions of the tables that carried it."""
    held = Held(text)
    lines = held.text.split("\n")
    starts = {table.line: n for n, table in enumerate(_tables(held))}
    wanted, kept = set(), []
    for at, line in enumerate(lines):
        if not _CHART_ONLY.search(line):
            kept.append(line)
            continue
        below = next((n for n in range(at + 1, len(lines)) if lines[n].strip()), None)
        if below in starts:
            wanted.add(starts[below])
        rest = _CHART_ONLY.sub("", line)
        if rest.strip():
            kept.append(rest)
    if len(kept) == len(lines) and kept == lines:
        return text, frozenset()
    return held.restore(re.sub(r"\n{3,}", "\n\n", "\n".join(kept))).strip(), frozenset(wanted)


def _unit(token: Optional[str]) -> Optional[str]:
    token = (token or "").rstrip(".,;:)]")
    return _SAME.get(token.casefold(), token) or None


def _value(text: str) -> Optional[Value]:
    match = _VALUE.fullmatch(text)
    if match is None:
        return None
    sign, digits, unit = match.groups()
    shown = ("-" if sign in ("-", "−") else "") + digits.replace(",", "")
    return Value(Decimal(shown), shown, _unit(unit))


def _states(passage: str, value: Value) -> bool:
    """Whether `passage` states `value`, never in another known unit."""
    for match in _STATED.finditer(passage):
        sign, digits, token = match.groups()
        if Decimal(digits.replace(",", "")) * (-1 if sign else 1) != value.number:
            continue
        unit = _unit(token)
        if unit not in _UNITS or value.unit is None or unit == value.unit:
            return True
    return False


def _names(passage: str, label: str) -> bool:
    """Whether `passage` holds the main words of a row's label."""
    number = _value(label)
    if number is not None:
        return _states(passage, number)
    said = set(fold(passage).split())
    wanted = [word for word in fold(label).split() if word not in _LINKING]
    return bool(wanted) and all(
        word in said or f"{word}s" in said or (len(word) > 3 and word.endswith("s") and word[:-1] in said)
        for word in wanted)


def _header_unit(name: str) -> Optional[str]:
    match = _HEADED.search(name)
    unit = _unit(next((g for g in match.groups() if g), None)) if match else None
    return unit if unit in _UNITS else None


def _shared(names: Sequence[str], values: list[list[Value]]) -> tuple[bool, Optional[str]]:
    """Whether every value is in one unit, and which; a unit may stand in the column's name."""
    units = {value.unit or _header_unit(name) for row in values for name, value in zip(names, row)}
    if len(units) != 1:
        return False, None
    [unit] = units
    if unit is None and any(set(fold(name).split()) <= _NAMELESS for name in names):
        return False, None
    if unit is None and len(names) > 1:
        # With no unit written, only shares of one are sure to be comparable.
        return all(0 <= value.number <= 1 for row in values for value in row), None
    return True, unit


def _positions(labels: list[str]) -> Optional[list[str]]:
    """The rows' own numbers when they are years or other increasing values."""
    values = [_value(label) for label in labels]
    if any(v is None for v in values) or len({v.unit for v in values}) != 1:
        return None
    numbers = [v.number for v in values]
    return [v.shown for v in values] if all(a < b for a, b in zip(numbers, numbers[1:])) else None


def _chart(table: Table, citations: Sequence) -> Optional[dict]:
    width = len(table.header)
    if len(table.rows) not in ROWS or any(len(row) != width for row in table.rows):
        return None
    # A column holding only citations is part of the row's sources, not a value.
    kept = [n for n in range(width) if n == 0 or any(row[n].text for row in table.rows)]
    names = [table.header[n].text for n in kept]
    labels = [row[0].text for row in table.rows]
    if (not 1 <= len(names) - 1 <= MOST_COLUMNS or (len(names) - 1) * len(labels) < FEWEST_VALUES
            or len({fold(label) for label in labels}) != len(labels)
            or not all(text and len(text) <= _LABEL_CHARS and "\\" not in text for text in (*labels, *names[1:]))):
        return None
    values = [[_value(row[n].text) for n in kept[1:]] for row in table.rows]
    if any(value is None for row in values for value in row):
        return None
    shared, unit = _shared(names[1:], values)
    if not shared:
        return None
    rows = []
    for row, label, stated in zip(table.rows, labels, values):
        numbers = list(dict.fromkeys(n for cell in row for n in cell.citations if 0 < n <= len(citations)))
        read = [text for text in (citations[n - 1].quote for n in numbers) if _names(text, label)]
        if not all(any(_states(text, value._replace(unit=unit)) for text in read) for value in stated):
            return None
        rows.append({"label": label, "values": [value.shown for value in stated], "citations": numbers})
    for row, at in zip(rows, _positions(labels) or ()):
        row["at"] = at
    return {"kind": KIND, "row_name": names[0], "columns": names[1:], "unit": unit, "rows": rows}


def read(answer: str, citations: Sequence, alone: frozenset[int] = frozenset()) -> tuple[tuple[dict, ...], bool]:
    """The charts a delivered answer's tables support, and whether a chart asked for alone has none."""
    tables = _tables(Held(answer))
    charts: dict[int, dict] = {}
    # The tables whose chart was asked for come first when there are more than two.
    for n in sorted(range(len(tables)), key=lambda n: (n not in alone, n)):
        chart = _chart(tables[n], citations) if len(charts) < MOST_CHARTS else None
        if chart is not None:
            charts[n] = {**chart, "chart_only": n in alone}
    return tuple(charts[n] for n in sorted(charts)), bool(alone - set(charts))
