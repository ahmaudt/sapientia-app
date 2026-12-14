# Copied from the St. Bede Guild Reader pipeline (StBedeReader/pipeline/citation.py)
# and adapted for the Daily Office; changes are noted inline.
"""Turn a ``Lec`` line into labelled reading slots and structured references.

This is the module that makes a wrong reading impossible, so it holds two rules
above all others:

1. **Nothing is assigned by position.** The psalm is recognised because its book
   is the Psalter; the Gospel because its book is an evangelist's and it closes
   the line. What remains, in order, are the readings. The Ordo's four-citation
   shape breaks on roughly one in six in-scope days, so counting slots is not a
   way to know what they are.
2. **"Non-scripture" is a closed set, never a fallback.** A slot is prose only
   when it matches a pattern named in :data:`PROSE_PATTERNS`. Anything that is
   neither valid grammar nor a named pattern raises, because absorbing it would
   silently drop a reading -- and a lector proclaiming the wrong text is the
   failure this whole pipeline exists to prevent.
"""

from __future__ import annotations

import datetime as dt
import re
from dataclasses import dataclass, field

HTML_DELIMITER = "♦"

#: Ordo abbreviation -> the heading the Ignatius RSV-2CE prints for that book.
#: The Ordo is inconsistent (both "Gn" and "Gen", both "Rv" and "Rev"), so every
#: variant observed in the 2026 edition is present, plus the rest of the canon
#: so a later year does not fail on a book this one happened not to use.
BOOK_NAMES: dict[str, str] = {
    # Pentateuch and history
    "Gn": "Genesis",
    "Gen": "Genesis",
    "Ex": "Exodus",
    "Exo": "Exodus",
    "Lv": "Leviticus",
    "Lev": "Leviticus",
    "Nm": "Numbers",
    "Nb": "Numbers",
    "Num": "Numbers",
    "Dt": "Deuteronomy",
    "Deut": "Deuteronomy",
    "Jos": "Joshua",
    "Josh": "Joshua",
    "Jgs": "Judges",
    "Judg": "Judges",
    "Ru": "Ruth",
    "Rt": "Ruth",
    "1 Sm": "1 Samuel",
    "1 Sam": "1 Samuel",
    "2 Sm": "2 Samuel",
    "2 Sam": "2 Samuel",
    "1 Kgs": "1 Kings",
    "1 Kg": "1 Kings",
    "2 Kgs": "2 Kings",
    "2 Kg": "2 Kings",
    "1 Chr": "1 Chronicles",
    "2 Chr": "2 Chronicles",
    "Ezr": "Ezra",
    "Neh": "Nehemiah",
    "Tb": "Tobit",
    "Tob": "Tobit",
    "Jdt": "Judith",
    "Est": "Esther",
    "1 Mc": "1 Maccabees",
    "2 Mc": "2 Maccabees",
    # Wisdom
    "Jb": "Job",
    "Job": "Job",
    "Ps": "Psalms",
    "Pss": "Psalms",
    "Prv": "Proverbs",
    "Prov": "Proverbs",
    "Eccl": "Ecclesiastes",
    "Qoh": "Ecclesiastes",
    "Sg": "Song of Solomon",
    "Song": "Song of Solomon",
    "Wis": "Wisdom of Solomon",
    "Sir": "Sirach",
    # Prophets
    "Is": "Isaiah",
    "Isa": "Isaiah",
    "Jer": "Jeremiah",
    "Lam": "Lamentations",
    "Bar": "Baruch",
    "Ez": "Ezekiel",
    "Ezek": "Ezekiel",
    "Dn": "Daniel",
    "Dan": "Daniel",
    "Hos": "Hosea",
    "Jl": "Joel",
    "Joel": "Joel",
    "Am": "Amos",
    "Ob": "Obadiah",
    "Obad": "Obadiah",
    "Jon": "Jonah",
    "Mi": "Micah",
    "Mic": "Micah",
    "Na": "Nahum",
    "Nah": "Nahum",
    "Hb": "Habakkuk",
    "Hab": "Habakkuk",
    "Zep": "Zephaniah",
    "Zeph": "Zephaniah",
    "Hg": "Haggai",
    "Hag": "Haggai",
    "Zec": "Zechariah",
    "Zech": "Zechariah",
    "Mal": "Malachi",
    # Gospels
    "Mt": "Matthew",
    "Mk": "Mark",
    "Lk": "Luke",
    "Jn": "John",
    # Acts and epistles
    "Acts": "The Acts of the Apostles",
    "Rom": "Romans",
    "1 Cor": "1 Corinthians",
    "2 Cor": "2 Corinthians",
    "Gal": "Galatians",
    "Eph": "Ephesians",
    "Phil": "Philippians",
    "Col": "Colossians",
    "1 Thes": "1 Thessalonians",
    "2 Thes": "2 Thessalonians",
    "1 Tm": "1 Timothy",
    "2 Tm": "2 Timothy",
    "Ti": "Titus",
    "Tit": "Titus",
    "Phlm": "Philemon",
    "Heb": "Hebrews",
    "Jas": "James",
    "1 Pt": "1 Peter",
    "2 Pt": "2 Peter",
    "1 Jn": "1 John",
    "2 Jn": "2 John",
    "3 Jn": "3 John",
    "Jude": "Jude",
    "Rv": "Revelation",
    "Rev": "Revelation",
}

GOSPELS = frozenset({"Matthew", "Mark", "Luke", "John"})
PSALTER = frozenset({"Psalms"})

#: Slots that are prose rather than citations. A slot may be classified
#: non-scripture ONLY by matching one of these; there is deliberately no
#: catch-all, because a catch-all would swallow a real reading.
PROSE_PATTERNS: dict[str, re.Pattern[str]] = {
    "sequence": re.compile(r"^\[?\s*opt\.?\s*Sequence", re.I),
    "procession_rubric": re.compile(r"^\(?\s*The .*(Procession|Gospel at)", re.I),
    "week_reference": re.compile(r"^\(?\s*(Ordinary Time|Week)\b", re.I),
    "bracketed_note": re.compile(r"^\[.*\]$"),
    "rubric_pilcrow": re.compile(r"^¶"),
    "readings_note": re.compile(
        r"^(any\s+readings|readings|the readings|Mass|Use at least)\b", re.I
    ),
    # Canticles appointed in place of a psalm, cited by name and Divine Worship
    # page rather than by chapter and verse. "Song of the Three Children" is
    # cited inside Daniel ("Dn 3: Song of the Three Children 2, 11-20"), so it
    # is matched anywhere in the slot rather than only at the start.
    "canticle": re.compile(
        r"^(Magnificat|Benedictus|Cantemus|Ecce Deus)\b"
        r"|Song of the Three\b"
        r"|\(DWDO\b",
        re.I,
    ),
    # Easter Vigil scaffolding: the Vigil's readings are given as an instruction
    # naming several options, not as a single citation.
    "vigil_instruction": re.compile(r"^(RSV2CE|Coverdale|NT Reading)\b", re.I),
}

PROSE_PATTERN_NAMES = frozenset(PROSE_PATTERNS)

#: A lectionary number spec: one number, a comma list ("42, 41" on Easter Day),
#: or a range ("707-712" for the Commons). Numbers may carry a letter or a dot.
LEC_NUMBER = r"\d+(?:\.\d+)?[a-z]?(?:\s*[,-]\s*\d+(?:\.\d+)?[a-z]?)*"
LEC_PREFIX_RE = re.compile(rf"^Lec\s+({LEC_NUMBER})\s*:\s*(.+)$", re.S)
EMBEDDED_LEC_RE = re.compile(rf"^Lec\s+{LEC_NUMBER}\s*:\s*")
PARENTHETICAL_RE = re.compile(r"\([^)]*\)")
BOOK_RE = re.compile(r"^((?:[1-3]\s+)?[A-Za-z]{1,5})\s+(.+)$", re.S)
#: chapter[:verse[parts]] optionally to chapter:verse[parts] or verse[parts].
#: Verse parts can run to several letters -- "12:10ab", "61:1-3abcd".
SPAN_RE = re.compile(
    r"^(\d+)(?::(\d+)([a-z]*))?(?:\s*-\s*(?:(\d+):)?(\d+|end)([a-z]*))?$"
)

# Daily Office additions --------------------------------------------------
#: The Office lectionary ends a reading "-end" ("Is 4:2-end", "Is 11:10-12:end").
#: The span keeps this sentinel as its end verse; extract resolves it to the
#: chapter's last verse in the RSV-2CE, so the bound is the Bible's, not a guess.
END = 10_000
#: Books of one chapter, which the Office cites by name alone ("Jude", "Ob").
SINGLE_CHAPTER_BOOKS = frozenset({"Obadiah", "Philemon", "2 John", "3 John", "Jude"})
#: "Dn 3:29-37 (Song of the Three Children 29-37) or Ez 1:4-5,26-end": the
#: RSV-2CE prints the Song of the Three inside Daniel 3 with its own verse
#: numbers, so "Dn 3:29-37" there and "Song of the Three Children 29-37" name
#: the same verses -- "Blessed are you, O Lord, God of our fathers" onwards --
#: and not the Hebrew Daniel 3:29-30. The parenthesis is what says so; the
#: reading is taken from the Song (daily_office.bible.SONG_OF_THREE).
SONG_OF_THREE_RE = re.compile(
    r"^Dn 3:\d+-\d+ \(Song of the Three Children (\d+)-(\d+)\)(?: or (.+))?$"
)
SONG_OF_THREE_BOOK = "Song of the Three Children"


def song_of_the_three(text: str) -> Ref | None:
    """The Song-of-the-Three reading a citation names, or None."""
    match = SONG_OF_THREE_RE.match(re.sub(r"\s+", " ", text).strip())
    if match is None:
        return None
    first, last = int(match.group(1)), int(match.group(2))
    return Ref(
        book=SONG_OF_THREE_BOOK,
        abbrev="Dn",
        ranges=[VerseRange(start_chapter=1, start_verse=first, end_chapter=1, end_verse=last)],
        raw_citation=text.partition(" or ")[0].strip(),
        alternative=match.group(3),
    )


#: Footnote markers the Ordo attaches to psalm verses, and the sentence that
#: explains them. The sentence is introduced by either a full stop or a comma:
#: "Ps 69:7*-9, 13-14. *Begin with ..." and "Ps 13:5*-6, *Skip 'But'".
FOOTNOTE_TAIL_RE = re.compile(r"[.,]\s*\*.*$", re.S)
FOOTNOTE_STAR_RE = re.compile(r"(?<=\d)\*")
#: Prose that follows a complete citation on the same slot.
TRAILING_NOTE_RE = re.compile(r"\s+(?:but|and)\s+add\b.*$", re.I | re.S)


class CitationError(ValueError):
    """Raised when a slot is neither valid grammar nor a named prose pattern."""


@dataclass(frozen=True)
class VerseRange:
    start_chapter: int
    start_verse: int | None = None
    end_chapter: int | None = None
    end_verse: int | None = None
    start_part: str | None = None
    end_part: str | None = None

    def __post_init__(self) -> None:
        if self.end_chapter is None:
            object.__setattr__(self, "end_chapter", self.start_chapter)
        if self.end_verse is None and self.start_verse is not None:
            object.__setattr__(self, "end_verse", self.start_verse)


@dataclass(frozen=True)
class Ref:
    book: str
    abbrev: str
    ranges: list[VerseRange]
    raw_citation: str
    alternative: str | None = None


@dataclass(frozen=True)
class Prose:
    text: str
    pattern: str


@dataclass(frozen=True)
class LecLine:
    number: str
    raw: str
    slots: list[Ref | Prose] = field(default_factory=list)
    first: Ref | None = None
    second: Ref | None = None
    psalm: Ref | None = None
    gospel: Ref | None = None

    @property
    def readings(self) -> list[Ref]:
        return [r for r in (self.first, self.second) if r is not None]


def _parse_span(text: str, raw: str, date: dt.date) -> VerseRange:
    match = SPAN_RE.match(text.strip())
    if not match:
        raise CitationError(
            f"{date.isoformat()}: cannot read verse span {text!r} in citation {raw!r}"
        )
    a_ch, a_v, a_part, b_ch, b_v, b_part = match.groups()
    return VerseRange(
        start_chapter=int(a_ch),
        start_verse=int(a_v) if a_v else None,
        end_chapter=int(b_ch) if b_ch else int(a_ch),
        end_verse=(END if b_v == "end" else int(b_v))
        if b_v
        else (int(a_v) if a_v else None),
        start_part=a_part or None,
        end_part=b_part or None,
    )


def _parse_spans(payload: str, raw: str, date: dt.date) -> list[VerseRange]:
    """Split a citation's verse part into ranges.

    Semicolons separate chapters; commas separate verse groups within the
    chapter most recently named, so ``64:1,3b-8`` yields two ranges in 64.
    """
    ranges: list[VerseRange] = []
    for group in payload.split(";"):
        group = group.strip()
        if not group:
            continue
        chapter: int | None = None
        for piece in group.split(","):
            piece = piece.strip()
            if not piece:
                continue
            # Daily Office: a piece is a fresh chapter:verse only when it opens
            # with one. "2 Chr 5:6-10, 13-6:2" continues chapter 5 at verse 13
            # and runs into 6, so the colon later in the piece is its end.
            if re.match(r"^\d+:", piece) or chapter is None:
                span = _parse_span(piece, raw, date)
            else:
                span = _parse_span(f"{chapter}:{piece}", raw, date)
            # A later bare verse belongs to the chapter the last span ended in.
            chapter = span.end_chapter or span.start_chapter
            ranges.append(span)
    if not ranges:
        raise CitationError(f"{date.isoformat()}: no verse span in citation {raw!r}")
    return ranges


def parse_citation(text: str, date: dt.date) -> Ref | Prose:
    """Parse one slot into a reference, or recognise it as named prose."""
    raw = re.sub(r"\s+", " ", text).strip()
    if not raw:
        raise CitationError(f"{date.isoformat()}: empty citation slot")

    for name, pattern in PROSE_PATTERNS.items():
        if pattern.search(raw):
            return Prose(text=raw, pattern=name)

    body = EMBEDDED_LEC_RE.sub("", raw)
    body = FOOTNOTE_TAIL_RE.sub("", body)
    body = PARENTHETICAL_RE.sub(" ", body)
    body = TRAILING_NOTE_RE.sub("", body)
    body = FOOTNOTE_STAR_RE.sub("", body)
    body = re.sub(r"\s+", " ", body).strip(" ,;.")
    # Daily Office: "Eccl 11 & 12", "Mal 3:1-6 & 4" -- '&' joins chapters.
    body = body.replace(" & ", "; ")

    alternative: str | None = None
    if " or " in body:
        body, _, alternative = body.partition(" or ")
        body = body.strip()
        alternative = alternative.strip() or None

    # A citation can be followed by a further clause introduced with ";" that is
    # prose rather than another chapter ("...; or, at an evening Mass, Lk 24").
    # Cutting it keeps the reading; parsing it would fail the whole slot.
    head, semicolon, tail = body.partition(";")
    if semicolon and not tail.strip()[:1].isdigit():
        body = head.strip()

    single = BOOK_NAMES.get(body)
    if single in SINGLE_CHAPTER_BOOKS:
        # Daily Office: a one-chapter book cited whole ("Jude", "Ob").
        return Ref(
            book=single,
            abbrev=body,
            ranges=[VerseRange(start_chapter=1)],
            raw_citation=body,
            alternative=alternative,
        )

    match = BOOK_RE.match(body)
    if not match:
        raise CitationError(
            f"{date.isoformat()}: cannot read a book name from citation {raw!r}"
        )

    abbrev = re.sub(r"\s+", " ", match.group(1)).strip()
    book = BOOK_NAMES.get(abbrev)
    if book is None:
        raise CitationError(
            f"{date.isoformat()}: unknown book abbreviation {abbrev!r} "
            f"in citation {raw!r}"
        )

    payload = match.group(2)
    if book in SINGLE_CHAPTER_BOOKS and ":" not in payload:
        # Daily Office: "Jude 1-16" counts verses; the book has one chapter.
        payload = f"1:{payload.strip()}"
    ranges = _parse_spans(payload, raw, date)
    return Ref(
        book=book,
        abbrev=abbrev,
        ranges=ranges,
        raw_citation=body,
        alternative=alternative,
    )


def parse_lec_line(line: str, date: dt.date) -> LecLine:
    """Parse a ``Lec`` line into slots labelled by content, never by position."""
    collapsed = re.sub(r"\s+", " ", line).strip()
    match = LEC_PREFIX_RE.match(collapsed)
    if not match:
        raise CitationError(
            f"{date.isoformat()}: no lectionary number in Lec line {collapsed!r}; "
            "the readings must be resolved by hand"
        )

    number, payload = match.group(1), match.group(2)
    slots = [
        parse_citation(part, date)
        for part in (p.strip() for p in payload.split(HTML_DELIMITER))
        if part
    ]

    refs = [s for s in slots if isinstance(s, Ref)]

    psalm = next((r for r in refs if r.book in PSALTER), None)
    gospel = refs[-1] if refs and refs[-1].book in GOSPELS else None

    readings = [r for r in refs if r is not psalm and r is not gospel]
    if len(readings) > 2:
        raise CitationError(
            f"{date.isoformat()}: {len(readings)} readings in Lec line "
            f"{collapsed!r}; expected at most a first and a second. Refusing to "
            "guess which two a lector should proclaim."
        )

    return LecLine(
        number=number,
        raw=collapsed,
        slots=slots,
        first=readings[0] if readings else None,
        second=readings[1] if len(readings) > 1 else None,
        psalm=psalm,
        gospel=gospel,
    )
