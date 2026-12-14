# Copied from the St. Bede Guild Reader pipeline (StBedeReader/pipeline/ordo.py)
# and adapted for the Daily Office; changes are noted inline.
"""Parse the Ordo HTML into one record per calendar day.

The Ordo is a liturgical document, not a data feed, and this module exists to
absorb its irregularities in one place so nothing downstream has to guess:

* The dated ``<tr id=YYYYMMDD>`` row usually carries the day's own cells, but at
  each month boundary it carries an ``<h2>`` month heading instead and the cells
  sit in a following row. 2025-11-30 -- the First Sunday of Advent, and the very
  first day of the Ordo -- is one of these.
* The lectionary cycle is stated more than once and changes at the Advent
  boundary, so it applies by position in the document rather than globally.
* A day may carry more than one ``Lec`` line (Palm Sunday has two).

Fields are read from their table cells. Substring tests over the whole block
over-match: they sweep ferias in as holy days.
"""

from __future__ import annotations

import datetime as dt
import html as html_module
import re
from dataclasses import dataclass, field
from pathlib import Path

DAY_ROW_RE = re.compile(r"^(\d{1,2})\s+(SUN|Mon|Tue|Wed|Thu|Fri|Sat)$")
DATED_ROW_RE = re.compile(r"<tr id=(\d{8})[^>]*>")
CELL_RE = re.compile(r"<td[^>]*>(.*?)</td>", re.S)
CYCLE_RE = re.compile(r"Lectionary Cycle:</u>\s*<br>\s*([^<]+)", re.S)

#: Liturgical colours as the Ordo prints them, used to recognise the colour cell
#: rather than assuming it is always last.
COLOURS = frozenset(
    {"Violet", "White", "Red", "Green", "Black", "Rose", "Rose/Violet", "Gold"}
)

OFFICE_MARKERS = ("Pss:", "Lessons:")

#: Rank words the Ordo sometimes runs into the title cell instead of giving them
#: a cell of their own. Longest first, so "Optional Memorial" is lifted whole.
RANK_WORDS = ("Optional Memorial", "Solemnity", "Feast", "Memorial", "HDO")


class OrdoError(RuntimeError):
    """Raised when the Ordo HTML cannot be read as expected."""


@dataclass(frozen=True)
class Day:
    date: dt.date
    weekday: str
    title: str
    rank: str
    colour: str | None
    is_holy_day: bool
    sunday_cycle: str
    cycle_line: str
    lec_lines: list[str] = field(default_factory=list)
    office_rows: list[str] = field(default_factory=list)
    # Daily Office addition: every row of the day's block as its cells, in
    # document order. ``office_rows`` above keeps only rows carrying "Pss:" or
    # "Lessons:", which drops every Evening Prayer row; daily_office.office
    # reads these instead.
    rows: list[list[str]] = field(default_factory=list)

    @property
    def is_sunday(self) -> bool:
        return self.weekday == "SUN"


def _text(fragment: str) -> str:
    """Strip tags and entities from a cell, normalising non-breaking spaces."""
    return (
        html_module.unescape(re.sub(r"<[^>]+>", " ", fragment))
        .replace("\xa0", " ")
        .replace("\t", " ")
        .strip()
    )


def _row_segments(block: str) -> list[tuple[int, str]]:
    """Yield (offset, row-html) for every row in a day block.

    The block starts *after* the dated row's opening tag, so its own cells are
    the first segment -- they are not preceded by a ``<tr>`` of their own.
    """
    segments: list[tuple[int, str]] = []
    pos = 0
    for piece in block.split("</tr>"):
        segments.append((pos, piece))
        pos += len(piece) + len("</tr>")
    return segments


def _cells(row_html: str) -> list[str]:
    return [_text(c) for c in CELL_RE.findall(row_html)]


def _cycle_at(cycles: list[tuple[int, str]], offset: int) -> tuple[str, str]:
    """The cycle line in force at a document offset, and its Sunday year."""
    current = ""
    for pos, line in cycles:
        if pos <= offset:
            current = line
        else:
            break
    if not current:
        raise OrdoError(
            f"no 'Lectionary Cycle:' heading found at or before offset {offset}; "
            "the Ordo always states its cycle before the first day"
        )
    sunday_year = current.split(" - ")[0].strip()
    return sunday_year, current.strip()


def parse_ordo(html: str) -> list[Day]:
    """Parse the Ordo HTML into one :class:`Day` per dated row."""
    cycles = [(m.start(), m.group(1).strip()) for m in CYCLE_RE.finditer(html)]

    matches = list(DATED_ROW_RE.finditer(html))
    if not matches:
        raise OrdoError("no dated <tr id=YYYYMMDD> rows found -- is this an Ordo?")

    days: list[Day] = []
    for index, match in enumerate(matches):
        block_start = match.end()
        block_end = matches[index + 1].start() if index + 1 < len(matches) else len(html)
        block = html[block_start:block_end]
        raw_date = match.group(1)
        date = dt.date(int(raw_date[:4]), int(raw_date[4:6]), int(raw_date[6:]))

        day_row = None
        day_offset = 0
        for offset, row_html in _row_segments(block):
            cells = _cells(row_html)
            if any(DAY_ROW_RE.match(c) for c in cells):
                day_row, day_offset = cells, offset
                break

        if day_row is None:
            raise OrdoError(
                f"{date.isoformat()}: no row carrying a day cell (e.g. '30 SUN') "
                "was found in this block. A dropped day is a dropped Sunday."
            )

        weekday = ""
        parts: list[str] = []
        for cell in day_row:
            day_match = DAY_ROW_RE.match(cell)
            if day_match is not None and not weekday:
                weekday = day_match.group(2)
            elif cell and day_match is None:
                parts.append(cell)

        colour = parts[-1] if parts and parts[-1] in COLOURS else None
        if colour is not None:
            parts = parts[:-1]

        title = parts[0] if parts else ""
        rank_bits = [p for p in parts[1:] if p]

        # The Ordo sometimes runs the rank into the title cell rather than
        # giving it its own. The title reaches a lector's screen, so lift the
        # rank words out instead of leaving "... OF GOD Solemnity HDO".
        for word in RANK_WORDS:
            if word in title:
                title = title.replace(word, " ")
                rank_bits.append(word)
        title = re.sub(r"\s{2,}", " ", title).strip(" ,;")

        rank = " ".join(dict.fromkeys(rank_bits)).strip()
        is_holy_day = "Solemnity" in rank or "HDO" in rank

        lec_lines: list[str] = []
        office_rows: list[str] = []
        rows: list[list[str]] = []
        for _, row_html in _row_segments(block):
            cells = _cells(row_html)
            if any(cells):
                rows.append([re.sub(r"\s+", " ", c) for c in cells])
            for cell in cells:
                if cell.startswith("Lec "):
                    lec_lines.append(cell)
            joined = " ".join(c for c in cells if c)
            if joined and any(marker in joined for marker in OFFICE_MARKERS):
                office_rows.append(joined)

        sunday_cycle, cycle_line = _cycle_at(cycles, block_start + day_offset)

        days.append(
            Day(
                date=date,
                weekday=weekday,
                title=title,
                rank=rank,
                colour=colour,
                is_holy_day=is_holy_day,
                sunday_cycle=sunday_cycle,
                cycle_line=cycle_line,
                lec_lines=lec_lines,
                office_rows=office_rows,
                rows=rows,
            )
        )

    return days


def parse_ordo_file(path: Path | str) -> list[Day]:
    return parse_ordo(Path(path).read_text(encoding="utf-8", errors="replace"))
