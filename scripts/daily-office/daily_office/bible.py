# Copied from the St. Bede Guild Reader pipeline (StBedeReader/pipeline/bible.py)
# and adapted for the Daily Office; changes are noted inline.
"""Index the Ignatius RSV-2CE so any book, chapter and verse can be addressed.

The source is the ePub edition, not the print PDF. That choice is the whole
reason this module is short: an ePub keeps the structure a lector's citation
needs, where ``pdftotext`` throws it away.

* ``toc.ncx`` carries 73 books and 1,334 chapters as navigation points, each
  anchored to an exact position. Chapter boundaries are therefore facts, not
  inferences. The PDF attempt had to guess them, because flattened text renders
  a chapter number and a verse number as the same digits -- and no positional,
  continuity or heading signal recovered the difference (Isaiah 28 has 29
  verses, so chapter 29's marker continues the verse run perfectly).
* Verse numbers are ``<sup>`` elements. A ``<sup>`` holding whitespace is
  poetry spacing rather than a verse, so only numbered ones count.
* Poetry indentation survives as leading non-breaking spaces, and the small-caps
  divine name as ``<small>``. Both belong to the text a lector reads.
"""

from __future__ import annotations

import html as html_module
import dataclasses
import re
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from pathlib import Path

NCX_NS = {"n": "http://www.daisy.org/z3986/2005/ncx/"}

#: ePub navigation title -> the book name the citation parser produces.
BOOK_TITLES: dict[str, str] = {
    "GENESIS": "Genesis",
    "THE BOOK OF EXODUS": "Exodus",
    "LEVITICUS": "Leviticus",
    "NUMBERS": "Numbers",
    "DEUTERONOMY": "Deuteronomy",
    "THE BOOK OF JOSHUA": "Joshua",
    "JUDGES": "Judges",
    "THE BOOK OF RUTH": "Ruth",
    "THE FIRST BOOK OF SAMUEL": "1 Samuel",
    "THE SECOND BOOK OF SAMUEL": "2 Samuel",
    "1 KINGS": "1 Kings",
    "SECOND BOOK OF KINGS": "2 Kings",
    "FIRST BOOK OF CHRONICLES": "1 Chronicles",
    "SECOND BOOK OF CHRONICLES": "2 Chronicles",
    "THE BOOK OF EZRA": "Ezra",
    "THE BOOK OF NEHEMIAH": "Nehemiah",
    "THE BOOK OF TOBIT": "Tobit",
    "THE BOOK OF JUDITH": "Judith",
    "THE BOOK OF ESTHER": "Esther",
    "THE BOOK OF JOB": "Job",
    "THE BOOK OF THE PSALMS": "Psalms",
    "THE BOOK OF THE PROVERBS": "Proverbs",
    "THE BOOK OF ECCLESIASTES": "Ecclesiastes",
    "THE SONG OF SOLOMON": "Song of Solomon",
    "THE WISDOM OF SOLOMON": "Wisdom of Solomon",
    "THE BOOK OF SIRACH": "Sirach",
    "THE BOOK OF THE PROPHET ISAIAH": "Isaiah",
    "THE BOOK OF JEREMIAH": "Jeremiah",
    "THE LAMENTATIONS OF JEREMIAH": "Lamentations",
    "THE BOOK OF BARUCH": "Baruch",
    "THE BOOK OF EZEKIEL": "Ezekiel",
    "THE BOOK OF DANIEL": "Daniel",
    "THE BOOK OF HOSEA": "Hosea",
    "THE BOOK OF JOEL": "Joel",
    "THE BOOK OF AMOS": "Amos",
    "THE BOOK OF OBADIAH": "Obadiah",
    "THE BOOK OF JONAH": "Jonah",
    "THE BOOK OF MICAH": "Micah",
    "THE BOOK OF NAHUM": "Nahum",
    "THE BOOK OF HABAKKUK": "Habakkuk",
    "THE BOOK OF ZEPHANIAH": "Zephaniah",
    "THE BOOK OF HAGGAI": "Haggai",
    "THE BOOK OF ZECHARIAH": "Zechariah",
    "THE BOOK OF MALACHI": "Malachi",
    "THE FIRST BOOK OF MACCABEES": "1 Maccabees",
    "THE SECOND BOOK OF MACCABEES": "2 Maccabees",
    "THE GOSPEL ACCORDING TO MATTHEW": "Matthew",
    "THE GOSPEL ACCORDING TO MARK": "Mark",
    "THE GOSPEL ACCORDING TO LUKE": "Luke",
    "THE GOSPEL ACCORDING TO JOHN": "John",
    "THE ACTS OF THE APOSTLES": "The Acts of the Apostles",
    "THE LETTER OF PAUL TO THE ROMANS": "Romans",
    "THE FIRST LETTER OF PAUL TO THE CORINTHIANS": "1 Corinthians",
    "THE SECOND LETTER OF PAUL TO THE CORINTHIANS": "2 Corinthians",
    "THE LETTER OF PAUL TO THE GALATIANS": "Galatians",
    "THE LETTER OF PAUL TO THE EPHESIANS": "Ephesians",
    "THE LETTER OF PAUL TO THE PHILIPPIANS": "Philippians",
    "THE LETTER OF PAUL TO THE COLOSSIANS": "Colossians",
    "THE FIRST LETTER OF PAUL TO THE THESSALONIANS": "1 Thessalonians",
    "THE SECOND LETTER OF PAUL TO THE THESSALONIANS": "2 Thessalonians",
    "THE FIRST LETTER OF PAUL TO TIMOTHY": "1 Timothy",
    "THE SECOND LETTER OF PAUL TO TIMOTHY": "2 Timothy",
    "THE LETTER OF PAUL TO TITUS": "Titus",
    "THE LETTER OF PAUL TO PHILEMON": "Philemon",
    "THE LETTER TO THE HEBREWS": "Hebrews",
    "THE LETTER OF JAMES": "James",
    "THE FIRST LETTER OF PETER": "1 Peter",
    "THE SECOND LETTER OF PETER": "2 Peter",
    "THE FIRST LETTER OF JOHN": "1 John",
    "THE SECOND LETTER OF JOHN": "2 John",
    "THE THIRD LETTER OF JOHN": "3 John",
    "THE LETTER OF JUDE": "Jude",
    "THE REVELATION TO JOHN (THE APOCALYPSE)": "Revelation",
}

#: A verse marker. The ePub sets these two different ways -- as a superscript
#: (``<span class="bold"><sup>3</sup></span>``) and as nested spans
#: (``<span class="bold"><span><span>17</span></span></span>``) -- so keying on
#: either element alone loses roughly a quarter of the verses. What both share
#: is a bold wrapper whose only content is the number.
#: Tags and whitespace interleave freely around the number -- a chapter anchor
#: often sits between them (``<sup> <a id="filepos5243007"></a>4</sup>``), so
#: the pattern must be able to step over either in any order.
VERSE_MARKER_RE = re.compile(
    r'<span class="bold">(?:<[^>]+>|\s)*(\d{1,3})(?:<[^>]+>|\s)*</span>', re.S
)

WHITE_CLASS_RE = re.compile(r"\.(calibre\d+)\s*\{[^}]*\bcolor:\s*white\b[^}]*\}", re.I)


def _remove_spacers(fragment: str, classes: frozenset[str]) -> str:
    """Daily Office: the ePub indents poetry with digits set in white ("0",
    "00", even "22") inside a <sup>. Read as markers they made Job 3:2 a verse
    "0" and gave 2 Kings 19:22 five times over; they are layout, not numbers.
    ``classes`` are the stylesheet's white-text classes."""
    for name in classes:
        fragment = re.sub(rf'<span class="{name}">[^<]*</span>', "", fragment)
    return fragment
JOINED_MARKER_RE = re.compile(
    r"(<sup[^>]*>)\s*(\d{1,3}),\s*(\d{1,3})\s*(</sup>(?:\s*</span>)?)"
)
THROUGH_RE = re.compile(r"^((?:<[^>]+>|\s)*)§through:(\d+)§")
CHAPTER_MARK_RE = re.compile(r"^\[\d+\]$")

#: Every superscript in the text, verse markers and footnotes alike.
SUP_RE = re.compile(r"<sup[^>]*>.*?</sup>", re.S)

#: A footnote marker: a link whose whole text is a single non-digit character --
#: a letter or an asterisk. There are 3,944 of them across the ePub; the only
#: other letter-only links are the table-of-contents book names, which are ten
#: times longer and never appear in chapter text. Left in place, the marker is
#: read aloud at the ambo ("He will not fail t or be discouraged").
FOOTNOTE_LINK_RE = re.compile(r"<a\b[^>]*>\s*([^<\s\d])\s*</a>", re.S)
#: A chapter's navigation label. Psalms carries dual numbering -- '11[10]' is
#: Hebrew 11, Septuagint 10 -- and the Ordo and the RSV-2CE both count the
#: Hebrew way, so the leading number is the one to index on.
CHAPTER_LABEL_RE = re.compile(r"(\d+)")

#: A bold span and what it wraps, up to its own close. Used to recognise
#: editorial headings, whose text sits *inside* the span. Non-greedy on
#: purpose: a poetry line can open with a bold wrapper left empty once its
#: footnote is removed, and a greedy match would run from that empty wrapper
#: to the end of the line and make the whole line look like a heading. That
#: dropped a clause from Isaiah 62:4, the Christmas Day first reading.
BOLD_SPAN_RE = re.compile(r'<span class="bold">.*?</span>', re.S)

#: The ePub's running head. It is its own paragraph, so it inherits the verse
#: number in force and merges into that verse: Isaiah 35:6 read "...break
#: forth in the wilderness, The Ignatius Bible and streams in the desert".
RUNNING_HEAD = "The Ignatius Bible"

#: The next book's front matter. A chapter that runs to the end of an ePub
#: file reaches it -- Proverbs 31:31 ended "...praise her in the gates.
#: Ecclesiastes Chapters 1 2 3 ... All Is Vanity" -- so it ends the chapter.
FRONT_MATTER = frozenset({"Chapters", *BOOK_TITLES.keys(), *BOOK_TITLES.values()})

PARA_SPLIT_RE = re.compile(r"</p\s*>", re.I)
TAG_RE = re.compile(r"<[^>]+>")
NBSP = "\xa0"


class BibleError(RuntimeError):
    """Raised when a book, chapter or verse cannot be addressed."""


@dataclass(frozen=True)
class Verse:
    book: str
    chapter: int
    verse: int
    text: str
    poetry: bool = False
    # Daily Office addition: the verse opens an ePub paragraph, so the Office
    # bundle can keep the RSV-2CE's own paragraphing.
    starts_paragraph: bool = False
    # Daily Office addition: the fragment follows a verse marker of its own
    # (rather than continuing the previous verse in a new paragraph).
    marked: bool = False
    # Daily Office addition: the RSV-2CE prints some verses joined under one
    # marker ("7, 8" in James 1); this is the last verse the text covers.
    through: int | None = None


@dataclass(frozen=True)
class ChapterRef:
    book: str
    number: int
    document: str
    anchor: str


def _clean(fragment: str) -> str:
    """Strip markup and page furniture, and collapse whitespace to words.

    All whitespace collapses, newlines included. A line break inside a
    paragraph is the ePub's own wrapping, never the text's -- poetry sets each
    line as its own paragraph -- and where an ePub file boundary falls inside
    a paragraph the running head arrives mid-sentence with a run of newlines
    on either side of it, which is how "The Ignatius Bible" ended up inside
    Isaiah 35:6 between "break forth in the wilderness," and "and streams in
    the desert". The phrase appears nowhere in scripture, so removing it
    outright is safe.
    """
    text = TAG_RE.sub("", fragment)
    text = html_module.unescape(text)
    text = text.replace(RUNNING_HEAD, " ")
    # Daily Office: the ePub marks 1,241 places that have a note with a bare
    # "*" in the text ("neither the immoral,* nor idolaters"), unlinked, so
    # FOOTNOTE_LINK_RE never sees it. An asterisk is never scripture.
    text = text.replace("*", " ")
    text = re.sub(r"\s+([,;:.!?”’])", r"\1", text) if "*" in fragment else text
    return re.sub(r"\s+", " ", text).strip()


def _strip_footnotes(fragment: str) -> str:
    """Remove footnote superscripts, keeping verse markers.

    Telling them apart by tag or attribute does not work: both are ``<sup>``,
    both may wrap an ``<a>``, and a verse marker's anchor can carry an ``href``
    to the notes as readily as a footnote's. What separates them is content --
    a verse marker holds a number, a footnote holds a letter. Getting this
    wrong deletes verse markers, which does not raise; it silently merges the
    verse into its predecessor, so a lector's reading quietly loses its start.
    """

    def keep(match: re.Match[str]) -> str:
        inner = TAG_RE.sub("", match.group(0))
        return match.group(0) if any(c.isdigit() for c in inner) else ""

    # Daily Office: a joined marker "7, 8" (James 1:7-8) becomes marker 7 with
    # a note of the last verse it covers, which _read_paragraphs picks up.
    fragment = JOINED_MARKER_RE.sub(r"\1\2\4§through:\3§", fragment)

    # Footnote links first. A verse number and a footnote letter can share one
    # superscript -- Isaiah 9:2 is '<sup> <a id=..></a>2 <span><a>q</a></span>'
    # -- and while that letter sits there the marker does not look like a
    # number, so the whole verse merges into its predecessor.
    return SUP_RE.sub(keep, FOOTNOTE_LINK_RE.sub("", fragment))


def _read_paragraphs(book: str, chapter: int, html: str) -> list[Verse]:
    """Read a chapter's paragraphs into verses, skipping what is not scripture.

    A verse's text can arrive in several paragraphs (poetry sets each line as
    its own), so this emits a fragment per paragraph and leaves the joining to
    :func:`_merge_fragments`.
    """
    verses: list[Verse] = []
    number = 1
    for paragraph in PARA_SPLIT_RE.split(html):
        if not paragraph.strip():
            continue
        if _clean(paragraph) in FRONT_MATTER:
            break
        if _is_heading(paragraph):
            continue
        poetry = _is_poetry(paragraph)
        opening = True
        marked = False
        through: int | None = None
        # split() alternates: text, marker, text, marker, ...
        for index, piece in enumerate(VERSE_MARKER_RE.split(paragraph)):
            if index % 2 == 1:
                number = int(piece)
                marked = True
                continue
            joined = THROUGH_RE.match(piece) if marked else None
            if joined:
                through = int(joined.group(2))
                piece = joined.group(1) + piece[joined.end() :]
            text = _clean(piece)
            # Daily Office: "[5]" marks where Esther 5's Hebrew text resumes
            # after the Greek addition; it is a signpost, not scripture.
            if text and CHAPTER_MARK_RE.match(text):
                continue
            if text:
                verses.append(
                    Verse(book, chapter, number, text, poetry, opening, marked, through if marked else None)
                )
                opening = False
                marked = False
                through = None
    return verses


def _drop_next_chapter_spill(chapter: int, verses: list[Verse]) -> list[Verse]:
    """Drop a tail that is really the next chapter's opening.

    That chapter's number is set before its toc anchor, so the slice can end
    holding it: Exodus 5 came back with 23 verses and a trailing "6", which is
    Exodus 6:1. Only the end is examined, so a verse of that number earlier in
    the chapter is untouched.
    """
    while len(verses) > 1 and verses[-1].verse == chapter + 1 < max(
        v.verse for v in verses
    ):
        verses = verses[:-1]
    return verses


def _merge_fragments(book: str, chapter: int, verses: list[Verse]) -> list[Verse]:
    """Join consecutive fragments carrying the same verse number."""
    merged: list[Verse] = []
    for verse in verses:
        if merged and merged[-1].verse == verse.verse:
            previous = merged.pop()
            verse = Verse(
                book,
                chapter,
                verse.verse,
                f"{previous.text} {verse.text}".strip(),
                previous.poetry or verse.poetry,
                previous.starts_paragraph,
                previous.marked,
                previous.through or verse.through,
            )
        merged.append(verse)
    return merged


def _strip_opening_number(chapter: int, verses: list[Verse]) -> list[Verse]:
    """Remove the chapter number the opening line carries.

    A psalm's carries the Septuagint number after it in brackets ("23 [22] The
    LORD is my shepherd"). Neither belongs to verse 1, and a lector must not
    read either aloud.
    """
    if not verses or verses[0].verse != 1:
        return verses
    head = verses[0]
    without = re.sub(rf"^{chapter}\b[\s:.]*(?:\[\d+\][\s:.]*)?", "", head.text).strip()
    if without == head.text:
        return verses
    return [
        Verse(head.book, chapter, 1, without, head.poetry, head.starts_paragraph),
        *verses[1:],
    ]


#: Daily Office: the RSV-2CE sets the Prayer of Azariah and the Song of the
#: Three Young Men inside Daniel 3 between 3:23 and 3:24, numbered on their own
#: from 1 to 68. Indexed as Daniel 3 they gave every number from 1 to 30 twice.
#: They are kept apart here: Daniel 3 is the Hebrew 1-30, and the inserted text
#: is this pseudo-book's chapter 1, which the Ordo cites as "Song of the Three
#: Children 29-37".
SONG_OF_THREE = "Song of the Three Children"


def _split_song_of_three(verses: list[Verse]) -> tuple[list[Verse], list[Verse]]:
    drops = [i for i in range(1, len(verses)) if verses[i].verse < verses[i - 1].verse]
    if len(drops) != 2 or verses[drops[0]].verse != 1 or verses[drops[1]].verse != 24:
        raise BibleError(
            f"Daniel 3: expected the Song of the Three inserted between 3:23 and "
            f"3:24, found drops at {[verses[i].verse for i in drops]}"
        )
    first, second = drops
    song = [dataclasses.replace(v, book=SONG_OF_THREE, chapter=1) for v in verses[first:second]]
    return verses[:first] + verses[second:], song


def _renumber_opening(book: str, chapter: int, verses: list[Verse]) -> list[Verse]:
    """Give verse 1 the fragments that carry the chapter's number as a marker.

    Daily Office: every leading fragment, not just the first. Isaiah 10:1 is
    poetry, two lines in two paragraphs, and only renumbering the first left
    the second as a verse "10" between 1 and 2.
    """
    if chapter == 1:
        return verses
    out = list(verses)
    for i, verse in enumerate(out):
        if verse.verse != chapter or (i > 0 and verse.marked):
            break  # 2 Kings 2:2 is a marker "2" of its own, after 2:1's "2"
        out[i] = Verse(book, chapter, 1, verse.text, verse.poetry, verse.starts_paragraph, verse.marked)
    return out


def _descent_to(number: int, verses: list[Verse]) -> int | None:
    """Daily Office: where a slice drops back to a marker reading ``number``
    (the next chapter's opening) and climbs from there to its end."""
    for i in range(1, len(verses)):
        if verses[i].verse == number and verses[i - 1].verse > number:
            tail = [v.verse for v in verses[i:]]
            if tail == sorted(tail) and len(set(tail)) > 1:
                return i
    return None


LEADING_NUMBER_RE = re.compile(r"^(\d{1,3})(?=[A-Z“‘\"'])")


def _leading_number(verses: list[Verse]) -> list[Verse]:
    """Daily Office: a slice that starts inside a verse marker's ``<sup>``
    keeps the marker as text ("13And he took up the coat"). Read it as the
    marker it is."""
    if not verses:
        return verses
    head = verses[0]
    match = LEADING_NUMBER_RE.match(head.text)
    if match is None:
        return verses
    number = int(match.group(1))
    text = head.text[match.end() :].strip()
    return [Verse(head.book, head.chapter, number, text, head.poetry, True), *verses[1:]]


#: Daily Office: verse markers the ePub itself leaves empty. 1 Maccabees 13:52
#: is printed as ``<sup><a id=...></a></sup>And Simon decreed`` -- no number --
#: so it reads as part of 13:51. The verse starts at the given words (RSV
#: 1 Mc 13:52, "And Simon decreed that every year they should celebrate this
#: day"); the split refuses to run unless they occur exactly once.
MISSING_MARKERS: dict[tuple[str, int, int], str] = {
    ("1 Maccabees", 13, 52): "And Simon decreed",
    # Each Beatitude is its own paragraph; 5:4's marker is an empty span.
    ("Matthew", 5, 4): "“Blessed are those who mourn",
}

#: Daily Office: markers the ePub prints with the wrong number. 1 Corinthians
#: 16:23 is printed "1" (a cross-reference link took the marker's place), so
#: "The grace of the Lord Jesus be with you" read as a second verse 1.
MISPRINTED_MARKERS: dict[tuple[str, int, int], str] = {
    ("1 Corinthians", 16, 23): "The grace of the Lord Jesus be with you",
}


def _repair_misprinted(book: str, chapter: int, verses: list[Verse]) -> list[Verse]:
    out = list(verses)
    for (b, c, number), opening in MISPRINTED_MARKERS.items():
        if (b, c) != (book, chapter) or any(v.verse == number for v in out):
            continue
        hits = [i for i, v in enumerate(out) if v.text.startswith(opening)]
        if len(hits) != 1:
            raise BibleError(f"{book} {chapter}:{number}: {opening!r} found {len(hits)} times")
        v = out[hits[0]]
        out[hits[0]] = Verse(book, chapter, number, v.text, v.poetry, v.starts_paragraph, True, v.through)
        out.sort(key=lambda x: x.verse)
    return out


def _restore_missing_markers(book: str, chapter: int, verses: list[Verse]) -> list[Verse]:
    for (b, c, number), opening in MISSING_MARKERS.items():
        if (b, c) != (book, chapter) or any(v.verse == number for v in verses):
            continue
        for i, verse in enumerate(verses):
            if verse.verse == number - 1:
                if verse.text.count(opening) != 1:
                    raise BibleError(
                        f"{book} {chapter}:{number}: {opening!r} is not in verse "
                        f"{number - 1} exactly once; the ePub has changed"
                    )
                head, _, tail = verse.text.partition(opening)
                return [
                    *verses[:i],
                    Verse(book, chapter, number - 1, head.strip(), verse.poetry, verse.starts_paragraph),
                    Verse(book, chapter, number, f"{opening}{tail}".strip(), verse.poetry, False),
                    *verses[i + 1 :],
                ]
        raise BibleError(f"{book} {chapter}:{number - 1} not found to restore {number}")
    return verses


def _split_run(book: str, verses: list[Verse], run: list[int]) -> list[list[Verse]]:
    """Divide a slice holding several chapters at its chapter breaks.

    Only ever called for a run the toc could not delimit. Verse numbers climb
    within a chapter, so a number lower than the one before it opens the next
    chapter. Splitting on every descent can over-cut -- a stray marker makes a
    false one -- so the largest descents are taken first and only as many as
    the run needs, which is known exactly: one per chapter after the first.
    """
    descents = sorted(
        (
            index
            for index in range(1, len(verses))
            if verses[index].verse < verses[index - 1].verse
        ),
        key=lambda index: verses[index - 1].verse - verses[index].verse,
        reverse=True,
    )
    if len(descents) < len(run) - 1:
        raise BibleError(
            f"{book}: a slice of {len(run)} chapters shows only "
            f"{len(descents)} chapter breaks; cannot divide it safely"
        )

    cuts = sorted(descents[: len(run) - 1])
    groups: list[list[Verse]] = []
    previous = 0
    for cut in [*cuts, len(verses)]:
        groups.append(verses[previous:cut])
        previous = cut
    return groups


def _is_heading(paragraph: str) -> bool:
    """An editorial section heading -- 'Judgment on the Oppressors'.

    It carries no verse marker and its whole text sits inside a bold span,
    which no verse does; the class names that would say so directly are
    generated per file and differ between them. Left in, the heading joins the
    end of the preceding verse and a lector reads it aloud.
    """
    if VERSE_MARKER_RE.search(paragraph):
        return False
    bold = BOLD_SPAN_RE.search(paragraph)
    if bold is None:
        return False
    return _clean(bold.group(0)) == _clean(paragraph) != ""


def _is_poetry(paragraph: str) -> bool:
    """Poetry keeps its hanging indent as leading non-breaking spaces."""
    stripped = TAG_RE.sub("", paragraph)
    return stripped[:1] == NBSP or stripped.lstrip("\n")[:1] == NBSP


class BibleIndex:
    """Addresses the RSV-2CE ePub by book, chapter and verse."""

    def __init__(self, root: Path, chapters: list[ChapterRef]) -> None:
        self._raw_cache: dict[tuple[str, int], list[Verse]] = {}
        self._spacers = frozenset(
            name
            for sheet in sorted(root.glob("*.css"))
            for name in WHITE_CLASS_RE.findall(sheet.read_text(encoding="utf-8", errors="replace"))
        )
        self._root: Path = root
        self._chapters: list[ChapterRef] = chapters
        self._by_key: dict[tuple[str, int], int] = {
            (c.book, c.number): i for i, c in enumerate(chapters)
        }
        self._documents: dict[str, str] = {}
        self._cache: dict[tuple[str, int], list[Verse]] = {}
        self._runs: dict[int, list[int]] = {}

    @property
    def books(self) -> set[str]:
        return {c.book for c in self._chapters}

    def _document(self, name: str) -> str:
        cached = self._documents.get(name)
        if cached is None:
            path = self._root / name
            if not path.exists():
                raise BibleError(f"ePub document {name} is missing from {self._root}")
            cached = path.read_text(encoding="utf-8", errors="replace")
            self._documents[name] = cached
        return cached

    def _anchor_position(self, position: int) -> int:
        """Where a chapter's toc anchor lands in its document, or -1."""
        ref = self._chapters[position]
        found = self._document(ref.document).find(f'id="{ref.anchor}"')
        return found

    def _run(self, position: int) -> list[int]:
        """The chapters this one has to be sliced together with.

        A chapter's anchor is sound when it lands after the previous chapter's
        in the same document. 46 do not -- the toc links them into an earlier
        chapter -- so they cannot start a slice of their own, and the chapter
        before them cannot end at one. Those chapters ride along with the last
        sound anchor before them and are separated afterwards.
        """
        cached = self._runs.get(position)
        if cached is not None:
            return cached

        start = position
        while start > 0 and not self._sound(start):
            start -= 1
        end = position
        while end + 1 < len(self._chapters) and not self._sound(end + 1):
            end += 1
        run = list(range(start, end + 1))
        for member in run:
            self._runs[member] = run
        return run

    def _sound(self, position: int) -> bool:
        """Does this chapter's anchor land where a chapter start could be?"""
        ref = self._chapters[position]
        here = self._anchor_position(position)
        if here < 0:
            return False
        if position == 0:
            return True
        previous = self._chapters[position - 1]
        if previous.document != ref.document:
            return True
        return here > self._anchor_position(position - 1)

    def _chapter_html(self, position: int) -> str:
        run = self._run(position)
        position = run[0]
        ref = self._chapters[position]
        document = self._document(ref.document)
        start = document.find(f'id="{ref.anchor}"')
        if start < 0:
            raise BibleError(
                f"{ref.book} {ref.number}: anchor {ref.anchor} not found in "
                f"{ref.document}"
            )
        # The anchor sits inside an <a> tag. Slicing from the attribute leaves a
        # tag fragment that survives tag-stripping and lands in verse 1's text.
        start = document.rfind("<", 0, start)

        after = run[-1] + 1
        following = self._chapters[after] if after < len(self._chapters) else None

        if following is not None and following.document == ref.document:
            found = document.find(f'id="{following.anchor}"')
            if found > start:
                return document[start : document.rfind("<", 0, found)]
            return document[start:]

        # The chapter runs to the end of this document -- and a chapter can
        # straddle the split, beginning near the end of one file and finishing
        # in the next. Isaiah 35 does, which is why its last verses went
        # missing when the slice stopped at the file boundary.
        parts = [document[start:]]
        if following is not None:
            nxt = self._document(following.document)
            found = nxt.find(f'id="{following.anchor}"')
            parts.append(nxt[: nxt.rfind("<", 0, found)] if found > 0 else nxt)
        return "".join(parts)

    def _chapter_verses(self, book: str, chapter: int) -> list[Verse]:
        cached = self._cache.get((book, chapter))
        if cached is not None:
            return cached
        if book == SONG_OF_THREE:
            self._chapter_verses("Daniel", 3)  # caches the Song as it splits
            return self._cache[(SONG_OF_THREE, 1)]

        position = self._by_key.get((book, chapter))
        if position is None:
            if book not in self.books:
                raise BibleError(f"unknown book {book!r}")
            highest = max(c.number for c in self._chapters if c.book == book)
            raise BibleError(f"{book} has no chapter {chapter} (it has {highest})")

        verses = self._raw_verses(book, chapter, position)
        # Daily Office: a toc anchor that lands mid-chapter. 2 Kings 2's points
        # at 2:13, so 2:1-12 arrive at the end of chapter 1's slice, opened by
        # a marker reading "2". Move them back to the chapter they belong to.
        following = self._by_key.get((book, chapter + 1))
        if following is not None:
            cut = _descent_to(chapter + 1, verses)
            if cut is not None and self._raw_verses(book, chapter + 1, following)[0].verse > 1:
                verses = verses[:cut]
        previous = self._by_key.get((book, chapter - 1))
        if previous is not None and verses and verses[0].verse > 1:
            before = self._raw_verses(book, chapter - 1, previous)
            cut = _descent_to(chapter, before)
            if cut is not None:
                spill = [dataclasses.replace(v, chapter=chapter) for v in before[cut:]]
                verses = _renumber_opening(book, chapter, spill) + verses
        verses = _drop_next_chapter_spill(chapter, verses)
        verses = _merge_fragments(book, chapter, verses)
        verses = _strip_opening_number(chapter, verses)
        if (book, chapter) == ("Daniel", 3):
            verses, song = _split_song_of_three(verses)
            self._cache[(SONG_OF_THREE, 1)] = song
        verses = _repair_misprinted(book, chapter, verses)
        verses = _restore_missing_markers(book, chapter, verses)

        self._cache[(book, chapter)] = verses
        return verses

    def _raw_verses(self, book: str, chapter: int, position: int) -> list[Verse]:
        """Daily Office: the chapter's own slice as unmerged fragments."""
        key = (book, chapter)
        cached = self._raw_cache.get(key)
        if cached is None:
            html = _remove_spacers(self._chapter_html(position), self._spacers)
            html = _strip_footnotes(html)
            cached = _read_paragraphs(book, chapter, html)
            cached = self._take_this_chapter(book, chapter, cached, position)
            cached = _leading_number(cached)
            # Genesis 7 and 1 Samuel 31 open on a marker reading the chapter
            # number, as chapters cut out of a run do.
            cached = _renumber_opening(book, chapter, cached)
            self._raw_cache[key] = cached
        return cached

    def _take_this_chapter(
        self, book: str, chapter: int, verses: list[Verse], position: int
    ) -> list[Verse]:
        """Cut this chapter out of a slice that holds several.

        46 of the toc's chapter anchors point backwards into an earlier
        chapter -- Isaiah 10's lands inside Isaiah 7 -- so those chapters have
        no sound anchor to start at, and the chapter before them has none to
        stop at. Such a run is sliced whole, between the nearest anchors that
        are sound, and divided here.
        """
        run = self._run(position)
        if len(run) == 1:
            return verses

        verses = _split_run(book, verses, run)[run.index(position)]
        # A chapter's opening verse is marked by the chapter number rather than
        # by "1" -- Isaiah 10 opens on a marker reading 10 -- so a chapter cut
        # out of a run starts with its own number in the verse slot.
        return _renumber_opening(book, chapter, verses)

    def verses(
        self, book: str, chapter: int, start_verse: int, end_verse: int
    ) -> list[Verse]:
        """Every verse from ``start_verse`` to ``end_verse`` inclusive."""
        found = self._chapter_verses(book, chapter)
        if not found:
            raise BibleError(f"{book} {chapter} is empty in the index")

        highest = max(v.verse for v in found)
        if end_verse > highest:
            raise BibleError(
                f"{book} {chapter}:{end_verse} is beyond the end of the chapter "
                f"(last verse is {highest}). Refusing to return a short reading."
            )

        wanted = [v for v in found if start_verse <= v.verse <= end_verse]
        if not wanted:
            raise BibleError(
                f"{book} {chapter}:{start_verse}-{end_verse} resolved to nothing; "
                f"the chapter has verses {min(v.verse for v in found)}-{highest}"
            )
        return wanted

    def chapter(self, book: str, chapter: int) -> list[Verse]:
        return self._chapter_verses(book, chapter)

    def chapter_count(self, book: str) -> int:
        return sum(1 for b, _ in self._by_key if b == book)

    def highest_chapter(self, book: str) -> int:
        return max((c for b, c in self._by_key if b == book), default=0)


def _read_toc(root: Path) -> list[ChapterRef]:
    toc = root / "toc.ncx"
    if not toc.exists():
        raise BibleError(
            f"{root} does not look like an unpacked ePub: no toc.ncx. "
            "Point --bible at the Ignatius Bible ePub directory."
        )

    tree = ET.parse(toc)
    nav_map = tree.getroot().find("n:navMap", NCX_NS)
    if nav_map is None:
        raise BibleError(f"{toc} has no navMap")

    chapters: list[ChapterRef] = []
    for section in nav_map.findall("n:navPoint", NCX_NS):
        for book_point in section.findall("n:navPoint", NCX_NS):
            label = book_point.find("n:navLabel/n:text", NCX_NS)
            content = book_point.find("n:content", NCX_NS)
            if label is None or content is None:
                continue
            book = BOOK_TITLES.get((label.text or "").strip())
            if book is None:
                continue  # front matter, maps, notes

            chapter_points = book_point.findall("n:navPoint", NCX_NS)
            if not chapter_points:
                # A single-chapter book: the book's own anchor is chapter 1.
                document, _, anchor = (content.get("src") or "").partition("#")
                chapters.append(ChapterRef(book, 1, document, anchor))
                continue

            for chapter_point in chapter_points:
                chapter_label = chapter_point.find("n:navLabel/n:text", NCX_NS)
                chapter_content = chapter_point.find("n:content", NCX_NS)
                if chapter_label is None or chapter_content is None:
                    continue
                raw = (chapter_label.text or "").strip()
                number = CHAPTER_LABEL_RE.match(raw)
                if number is None:
                    continue
                document, _, anchor = (chapter_content.get("src") or "").partition("#")
                chapters.append(ChapterRef(book, int(number.group(1)), document, anchor))

    return chapters


def build_index(epub_dir: Path | str) -> BibleIndex:
    """Build a book/chapter/verse index over the unpacked Ignatius Bible ePub."""
    root = Path(epub_dir)
    if root.is_file():
        raise BibleError(
            f"{root} is a file. This pipeline reads the unpacked ePub directory "
            "(the one containing toc.ncx)."
        )
    if not root.exists():
        raise BibleError(
            f"Bible ePub not found at {root}. Set DAILY_OFFICE_BIBLE_EPUB to the .epub file."
        )

    chapters = _read_toc(root)
    index = BibleIndex(root, chapters)
    if len(index.books) != 73:
        raise BibleError(
            f"index found {len(index.books)} books, expected 73: "
            f"{sorted(set(BOOK_TITLES.values()) - index.books)}"
        )

    # A hole in a book's chapter numbering means chapters were dropped while
    # reading the navigation. Psalms lost 136 of 150 that way -- their labels
    # carry the Septuagint number alongside the Hebrew -- and nothing said so:
    # the book was present, the count was simply wrong. Refuse to hand back a
    # half-indexed Bible.
    partial = {
        book: (index.chapter_count(book), index.highest_chapter(book))
        for book in sorted(index.books)
        if index.chapter_count(book) != index.highest_chapter(book)
    }
    if partial:
        raise BibleError(
            f"books indexed with gaps in their chapter numbering "
            f"(count, highest): {partial}"
        )
    return index
