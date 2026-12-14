"""Read Morning and Evening Prayer out of a day's Ordo rows.

The Ordo prints the Office under the Mass, in rows of its own. Every shape
below was seen in the 2026 and 2027 Ordos and has a test built from the real
row (tests/test_office.py):

* ``MP | Pss: | 1-3 | Lessons: | Is 3:1-15 ♦ Mk 1:1-20`` -- Morning Prayer,
  optionally followed by a note: ``Te Deum`` (DW:DO's own marker that the Te
  Deum is said after the first lesson).
* ``EP | | 4, 7 | | Is 4:2-end ♦ Rv 6`` -- Evening Prayer of the day. The
  labels "Pss:" and "Lessons:" are left out; the cells sit in the same columns.
* ``EP 2 | | 114-115 | | ...`` -- Second Evensong of a Sunday or feast: still
  this day's Evening Prayer, and this day's Collect.
* ``EP 1 | of The Second Sunday of Advent`` followed by an unlabelled
  ``| | Pss: | 110, 116-117 | Lessons: | ...`` row -- **First Evensong** of
  the following Sunday or feast. It replaces this day's Evening Prayer, and its
  Collect is the next day's. The unlabelled row is the content of the
  ``EP 1`` heading above it, never an office of its own.
* ``USA:`` / ``Can:`` rows split the day into national calendars. This bundle
  follows the USA calendar (prayer.covert.org's default), so Canadian rows are
  read and set aside.
* A ``❖`` note *after* the day's office introduces rows for the Cathedral of
  Our Lady of Walsingham alone (its title and dedication). They are local
  observances and are set aside too. A ``❖`` note *before* the office is
  information about the day and changes nothing.

Anything else -- two Morning Prayers for one calendar, an Evening Prayer with
no psalms -- raises, and the day goes to the anomaly report.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

LABEL_RE = re.compile(r"^(MP|EP)(?:\s+([12]))?(?:\s+(of\s+.*))?$")
INLINE_RE = re.compile(r"^Pss:\s*(.+?)\s+Lessons:\s*(.+)$")
REGION_CELLS = {"USA:": "USA", "Can:": "Can"}
REGION = "USA"


class OfficeError(ValueError):
    """Raised when a day's office rows cannot be read unambiguously."""


@dataclass(frozen=True)
class OfficeRow:
    office: str  # "MP" or "EP"
    kind: str  # "" plain, "1" First Evensong of the next day, "2" Second Evensong
    of: str  # "The Second Sunday of Advent" for an EP 1, else ""
    psalms: str
    lessons: str
    notes: tuple[str, ...] = ()
    region: str | None = None
    local: bool = False


@dataclass(frozen=True)
class DayOffice:
    mp: OfficeRow
    ep: OfficeRow
    set_aside: list[OfficeRow] = field(default_factory=list)

    @property
    def first_evensong(self) -> bool:
        return self.ep.kind == "1"


def _content(cells: list[str]) -> tuple[str, str, tuple[str, ...]]:
    """psalms, lessons and trailing notes from the cells after the label."""
    if len(cells) == 1:
        inline = INLINE_RE.match(cells[0])
        if inline:
            return inline.group(1).strip(), inline.group(2).strip(), ()
    values = [c for c in cells if c not in ("Pss:", "Lessons:")]
    if len(values) < 2:
        raise OfficeError(f"an office row without psalms and lessons: {cells!r}")
    return values[0], values[1], tuple(values[2:])


def read_rows(rows: list[list[str]]) -> list[OfficeRow]:
    """Every office row of a day, labelled with its region and locality."""
    found: list[OfficeRow] = []
    region: str | None = None
    local = False
    pending: tuple[str, str, str] | None = None  # an EP 1 heading awaiting content

    for cells in rows:
        values = [c for c in cells if c]
        if not values:
            continue
        first = values[0]
        if first.startswith("❖"):
            # A note that follows the day's office introduces a local variant
            # ("❖ But at the Cathedral of Our Lady of Walsingham, ...:"). A note
            # before it is information about the day -- "❖ At the Cathedral,
            # the Dedication is celebrated as a Solemnity. Elsewhere ... as a
            # Feast." (2027-02-15) -- and the rows after it are the general ones.
            local = bool(found)
            continue
        if len(values) == 1 and first in REGION_CELLS:
            region = REGION_CELLS[first]
            continue

        label = LABEL_RE.match(first)
        if label:
            office, kind, of = label.group(1), label.group(2) or "", label.group(3) or ""
            rest = values[1:]
            if rest and rest[0].startswith("of "):
                of, rest = rest[0], rest[1:]
            if not rest:
                pending = (office, kind, of)
                continue
            psalms, lessons, notes = _content(rest)
            found.append(
                OfficeRow(office, kind, of[3:].strip(), psalms, lessons, notes, region, local)
            )
            pending = None
            continue

        if pending is not None and (first == "Pss:" or first.startswith("Pss: ")):
            office, kind, of = pending
            psalms, lessons, notes = _content(values)
            found.append(
                OfficeRow(office, kind, of[3:].strip(), psalms, lessons, notes, region, local)
            )
            pending = None
            continue

    if pending is not None:
        raise OfficeError(f"{pending[0]} {pending[1]} {pending[2]} has no psalms or lessons")
    return found


def day_office(rows: list[list[str]]) -> DayOffice:
    """The day's Morning and Evening Prayer for the USA calendar, or raise."""
    all_rows = read_rows(rows)
    kept = [r for r in all_rows if not r.local and r.region in (None, REGION)]
    set_aside = [r for r in all_rows if r not in kept]
    mp = [r for r in kept if r.office == "MP"]
    ep = [r for r in kept if r.office == "EP"]
    if len(mp) != 1 or len(ep) != 1:
        raise OfficeError(
            f"expected one MP and one EP, found {len(mp)} MP and {len(ep)} EP: "
            f"{[(r.office, r.kind, r.psalms) for r in kept]!r}"
        )
    if mp[0].kind:
        raise OfficeError(f"Morning Prayer labelled {mp[0].kind!r}")
    return DayOffice(mp[0], ep[0], set_aside)


# --- Psalm cells -------------------------------------------------------------

ROMAN = {
    numeral: index
    for index, numeral in enumerate(
        "I II III IV V VI VII VIII IX X XI XII XIII XIV XV XVI XVII XVIII XIX XX XXI XXII".split(),
        start=1,
    )
}

#: Divisions of the long psalms that the Ordo cites as "18:I", "107:II".
#: Source: PsalmPartTwoTitles in prayer.covert.org/include/prayerscripts.js
#: (the approved DW:DO implementation), which gives each part's first verse.
#: Part II runs to the end of the psalm in the 1928 psalter, so its last verse
#: is the psalter's, not a number copied from covert. Psalms 69 and 104 are
#: only ever cited as Part I in the Ordo; their Part II starts are covert's.
PSALM_PARTS: dict[int, dict[str, int]] = {
    18: {"I": 1, "II": 21},
    37: {"I": 1, "II": 18},
    69: {"I": 1, "II": 22},
    78: {"I": 1, "II": 41},
    89: {"I": 1, "II": 20},
    104: {"I": 1, "II": 24},
    105: {"I": 1, "II": 23},
    106: {"I": 1, "II": 19},
    107: {"I": 1, "II": 33},
}

ITEM_WHOLE = re.compile(r"^(\d+)$")
ITEM_RANGE = re.compile(r"^(\d+)-(\d+)$")
ITEM_OPTIONAL_TAIL = re.compile(r"^(\d+)-\((\d+)\)$")
ITEM_PART = re.compile(r"^(\d+):([IVX]+)(?:-([IVX]+))?$")
ITEM_VERSES = re.compile(r"^(\d+):(\d+)-(\d+)$")


@dataclass(frozen=True)
class PsalmRef:
    psalm: int
    start: int | None = None  # None: the whole psalm
    end: int | None = None
    #: Said only when it was not already the invitatory ("94-(95)").
    unless_invitatory: bool = False

    def as_json(self) -> dict[str, int]:
        out: dict[str, int] = {"psalm": self.psalm}
        if self.start is not None and self.end is not None:
            out["from"] = self.start
            out["to"] = self.end
        return out


@dataclass(frozen=True)
class PsalmCell:
    raw: str
    refs: list[PsalmRef]
    alternative: str | None = None


def parse_psalms(cell: str, verse_counts: dict[int, int]) -> PsalmCell:
    """Parse an Ordo psalm cell: "146-147", "24, 29", "119:I-III", "107:II, 108",
    "78:1-8,19-30", "94-(95)", "111, 127, 147 or 110, 113, 122".

    An "or" offers a choice of psalms; the first, as printed, is taken and the
    rest kept as ``alternative``.
    """
    raw = re.sub(r"\s+", " ", cell).strip()
    chosen, _, alternative = raw.partition(" or ")
    refs: list[PsalmRef] = []

    def count(number: int) -> int:
        if number not in verse_counts:
            raise OfficeError(f"psalm {number} in {raw!r} is not in the psalter")
        return verse_counts[number]

    for item in (piece.strip() for piece in chosen.split(",")):
        if not item:
            continue
        if match := ITEM_WHOLE.match(item):
            refs.append(PsalmRef(int(match.group(1))))
        elif match := ITEM_OPTIONAL_TAIL.match(item):
            first, last = int(match.group(1)), int(match.group(2))
            refs.extend(PsalmRef(n) for n in range(first, last))
            refs.append(PsalmRef(last, unless_invitatory=True))
        elif match := ITEM_RANGE.match(item):
            first, last = int(match.group(1)), int(match.group(2))
            previous = refs[-1] if refs else None
            if (
                previous is not None
                and previous.end is not None
                and previous.end < first <= last <= count(previous.psalm)
            ):
                # "78:1-8,19-30": a bare range after a verse range continues
                # that psalm when it carries on past where the last one ended.
                refs.append(PsalmRef(previous.psalm, first, last))
            elif first < last:
                refs.extend(PsalmRef(n) for n in range(first, last + 1))
            else:
                raise OfficeError(f"cannot read psalm range {item!r} in {raw!r}")
        elif match := ITEM_PART.match(item):
            number = int(match.group(1))
            first_part, last_part = match.group(2), match.group(3) or match.group(2)
            if number == 119:
                if first_part not in ROMAN or last_part not in ROMAN:
                    raise OfficeError(f"unknown section of Psalm 119 in {raw!r}")
                refs.append(
                    PsalmRef(119, ROMAN[first_part] * 8 - 7, ROMAN[last_part] * 8)
                )
            else:
                parts = PSALM_PARTS.get(number)
                if parts is None or first_part not in parts or last_part not in parts:
                    raise OfficeError(f"no division {item!r} known for {raw!r}")
                order = list(parts)
                after = order.index(last_part) + 1
                end = parts[order[after]] - 1 if after < len(order) else count(number)
                refs.append(PsalmRef(number, parts[first_part], end))
        elif match := ITEM_VERSES.match(item):
            refs.append(
                PsalmRef(int(match.group(1)), int(match.group(2)), int(match.group(3)))
            )
        else:
            raise OfficeError(f"cannot read psalm item {item!r} in {raw!r}")

    for ref in refs:
        highest = count(ref.psalm)
        if ref.end is not None and (ref.start is None or not 1 <= ref.start <= ref.end <= highest):
            raise OfficeError(
                f"Psalm {ref.psalm}:{ref.start}-{ref.end} is outside its "
                f"{highest} verses, in {raw!r}"
            )
    if not refs:
        raise OfficeError(f"no psalm in {raw!r}")
    return PsalmCell(raw, refs, alternative.strip() or None)


def split_lessons(cell: str) -> list[str]:
    """The two lessons of an office row, in order, as the Ordo prints them."""
    lessons = [part.strip() for part in cell.split("♦") if part.strip()]
    if len(lessons) != 2:
        raise OfficeError(f"expected two lessons in {cell!r}, found {len(lessons)}")
    return lessons
