# Copied from the St. Bede Guild Reader pipeline (StBedeReader/pipeline/extract.py)
# and adapted for the Daily Office; changes are noted inline.
"""Resolve a citation to the text a lector will actually proclaim.

The addressing layer is :mod:`pipeline.bible`; this module turns a parsed
:class:`~pipeline.citation.Ref` into an ordered reading and refuses to return
one that is short. That refusal is the point of the module. A reading missing
its last two verses looks complete on the page, and the lector finds out at the
ambo -- so every boundary is checked against the citation that asked for it,
and a mismatch raises rather than truncating.

A cited verse *part* is deliberately ignored: ``1 Thes 1:1-5b`` is read as
``1:1-5``, verse 5 entire. The RSV-2CE marks no division inside a verse, so
the cut is the lectionary editor's and cannot be derived from the text --
guessing it was tried and refuted against known pairs (``Is 63:16d`` would
need six units where the verse offers two), and a wrong guess hands a lector
the wrong words. 31 of the 146 in-scope 2026 readings carry one. The Ordo's
own citation string is kept verbatim on the reading, letter and all, so
nothing about what was asked for is lost.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from daily_office import bible, citation


class ExtractError(RuntimeError):
    """Raised when a citation cannot be resolved to a complete reading."""


@dataclass(frozen=True)
class Line:
    """One verse of a reading. The number stays beside the words, never in
    them: Proclamation hides it and Reading shows it."""

    chapter: int
    verse: int
    text: str
    poetry: bool = False
    starts_paragraph: bool = False
    #: The last verse a joined marker covers ("7, 8"), else None.
    through: int | None = None


@dataclass(frozen=True)
class Reading:
    book: str
    #: The Ordo's citation verbatim, verse-part letters included, so what was
    #: asked for stays visible even where the part letter is not honoured.
    citation_text: str
    lines: list[Line] = field(default_factory=list)

    @property
    def text(self) -> str:
        return "\n".join(line.text for line in self.lines)


#: Daily Office addition. Verses the RSV-2CE does not print in its text (it
#: gives them in a footnote, following the critical text), so a range across
#: them is complete without them. Each was checked in the ePub: the verse
#: before runs straight on to the verse after. tests/test_bible.py keeps
#: checking that each is absent and its neighbours present. The Office
#: lectionary cites ranges across all of these; the Mass lectionary never did,
#: which is why the St. Bede pipeline had no need of the list.
RSV_OMITTED: frozenset[tuple[str, int, int]] = frozenset(
    {
        ("Matthew", 12, 47), ("Matthew", 17, 21), ("Matthew", 18, 11),
        ("Matthew", 23, 14), ("Mark", 7, 16), ("Mark", 9, 44), ("Mark", 9, 46),
        ("Mark", 11, 26), ("Mark", 15, 28), ("Luke", 17, 36), ("Luke", 23, 17),
        ("John", 5, 4), ("The Acts of the Apostles", 8, 37),
        ("The Acts of the Apostles", 15, 34), ("The Acts of the Apostles", 24, 7),
        ("The Acts of the Apostles", 28, 29), ("Romans", 16, 24),
        # Sirach: verses of the longer Greek text the RSV relegates to notes.
        ("Sirach", 10, 21), ("Sirach", 11, 15), ("Sirach", 11, 16), ("Sirach", 18, 3),
        ("Sirach", 17, 5), ("Sirach", 17, 16), ("Sirach", 17, 18),
        ("Sirach", 17, 21), ("Sirach", 22, 9), ("Sirach", 22, 10), ("Sirach", 24, 18),
        ("Sirach", 24, 24),
        # Esther 5:1-2: the RSV-2CE prints the Greek form of these verses as
        # Addition D (15:4-16) and resumes the Hebrew text at 5:3 under "[5]".
        ("Esther", 5, 1), ("Esther", 5, 2),
    }
)  # fmt: skip


def check_contiguous(
    ref: citation.Ref, span: citation.VerseRange, verses: list[bible.Verse]
) -> None:
    """Refuse a range with a hole in it.

    The index can only lose a verse silently -- a missing marker merges it into
    its predecessor -- so the hole shows up here as a gap in the numbering and
    nowhere else.
    """
    if not verses:
        raise ExtractError(
            f"{ref.raw_citation}: {ref.book} {span.start_chapter} "
            f"resolved to no verses at all"
        )
    within = [v for v in verses if v.chapter == verses[0].chapter]
    numbers = [n for v in within for n in range(v.verse, (v.through or v.verse) + 1)]
    expected = list(range(numbers[0], numbers[-1] + 1))
    expected = [n for n in expected if (ref.book, verses[0].chapter, n) not in RSV_OMITTED]
    if numbers != expected:
        missing = sorted(set(expected) - set(numbers))
        raise ExtractError(
            f"{ref.raw_citation}: {ref.book} {verses[0].chapter} is missing "
            f"verse(s) {missing} inside a contiguous range. Refusing to return "
            f"a short reading."
        )


def _span_verses(
    index: bible.BibleIndex, ref: citation.Ref, span: citation.VerseRange
) -> list[bible.Verse]:
    """Resolve one range, following it across a chapter boundary if it runs on."""
    start_chapter = span.start_chapter
    end_chapter = span.end_chapter or start_chapter

    try:
        if span.start_verse is None:
            # A whole-chapter citation ("Dn 3").
            return [
                v
                for c in range(start_chapter, end_chapter + 1)
                for v in index.chapter(ref.book, c)
            ]

        if start_chapter == end_chapter:
            verses = index.verses(
                ref.book,
                start_chapter,
                span.start_verse,
                span.end_verse or span.start_verse,
            )
            check_contiguous(ref, span, verses)
            return verses

        # A range that crosses chapters: the rest of the first chapter, every
        # chapter in between whole, then the last chapter up to its cited verse.
        collected: list[bible.Verse] = []
        first = index.chapter(ref.book, start_chapter)
        collected.extend(v for v in first if v.verse >= span.start_verse)
        for middle in range(start_chapter + 1, end_chapter):
            collected.extend(index.chapter(ref.book, middle))
        collected.extend(index.verses(ref.book, end_chapter, 1, span.end_verse or 1))
        return collected
    except bible.BibleError as exc:
        raise ExtractError(f"{ref.raw_citation}: {exc}") from exc


def _resolve_end(index: bible.BibleIndex, ref: citation.Ref) -> citation.Ref:
    """Daily Office: replace an "-end" bound with the chapter's last verse.

    The bound comes from the RSV-2CE itself, so "Is 4:2-end" reads to Isaiah
    4:6 because the Bible says chapter 4 ends there.
    """
    resolved: list[citation.VerseRange] = []
    for span in ref.ranges:
        if span.end_verse == citation.END:
            last_chapter = span.end_chapter or span.start_chapter
            try:
                last = max(v.verse for v in index.chapter(ref.book, last_chapter))
            except bible.BibleError as exc:
                raise ExtractError(f"{ref.raw_citation}: {exc}") from exc
            span = citation.VerseRange(
                start_chapter=span.start_chapter,
                start_verse=span.start_verse if span.start_verse is not None else 1,
                end_chapter=last_chapter,
                end_verse=last,
                start_part=span.start_part,
                end_part=span.end_part,
            )
        resolved.append(span)
    return citation.Ref(
        ref.book, ref.abbrev, resolved, ref.raw_citation, ref.alternative
    )


def extract(index: bible.BibleIndex, ref: citation.Ref) -> Reading:
    """Resolve a citation to an ordered, gap-checked reading.

    Verse-part letters are ignored -- the range runs whole verse to whole
    verse -- which is what :func:`_span_verses` already does by reading only
    the verse numbers of each range.
    """
    ref = _resolve_end(index, ref)
    lines: list[Line] = []
    seen: set[tuple[int, int]] = set()

    for span in ref.ranges:
        in_span: set[tuple[int, int]] = set()
        for verse in _span_verses(index, ref, span):
            key = (verse.chapter, verse.verse)
            if key in in_span:
                # Daily Office: one range yielding a verse twice means the
                # index holds two texts under one number. Refuse, never pick.
                raise ExtractError(
                    f"{ref.raw_citation}: {ref.book} {key[0]}:{key[1]} appears twice"
                )
            in_span.add(key)
            if key in seen:
                continue
            seen.add(key)
            lines.append(
                Line(
                    verse.chapter,
                    verse.verse,
                    verse.text,
                    verse.poetry,
                    verse.starts_paragraph,
                    verse.through,
                )
            )

    if not lines:
        raise ExtractError(f"{ref.raw_citation}: resolved to no text")

    _check_boundaries(ref, lines)
    _check_runs(ref, lines)
    return Reading(ref.book, ref.raw_citation, lines)


def _check_boundaries(ref: citation.Ref, lines: list[Line]) -> None:
    """The reading must begin at the first cited verse and end at the last."""
    first_span = ref.ranges[0]
    last_span = ref.ranges[-1]

    if first_span.start_verse is not None:
        want = (first_span.start_chapter, first_span.start_verse)
        if (lines[0].chapter, lines[0].verse) != want:
            raise ExtractError(
                f"{ref.raw_citation}: reading starts at "
                f"{lines[0].chapter}:{lines[0].verse}, not {want[0]}:{want[1]}"
            )

    if last_span.end_verse is not None:
        want = (last_span.end_chapter or last_span.start_chapter, last_span.end_verse)
        # Daily Office: "Mk 11:1-26" ends on a verse the RSV-2CE omits.
        while (ref.book, *want) in RSV_OMITTED:
            want = (want[0], want[1] - 1)
        if (lines[-1].chapter, lines[-1].verse) != want:
            raise ExtractError(
                f"{ref.raw_citation}: reading ends at "
                f"{lines[-1].chapter}:{lines[-1].verse}, not {want[0]}:{want[1]}"
            )


def _check_runs(ref: citation.Ref, lines: list[Line]) -> None:
    """Daily Office: every verse in order, nothing skipped, within each range.

    St. Bede checks a single-chapter range for holes; a range that crosses
    chapters ("Is 13:1-14:2", "Eccl 11 & 12") was only checked at its ends.
    The Office cites many of those, so each one is walked verse by verse here:
    within a chapter the numbers must climb by one (or step over a verse the
    RSV-2CE omits), and a new chapter must open on verse 1.
    """
    cited_starts = {(r.start_chapter, r.start_verse or 1) for r in ref.ranges}
    for previous, line in zip(lines, lines[1:]):
        here = (line.chapter, line.verse)
        if here in cited_starts:
            continue
        if line.chapter == previous.chapter:
            step = (previous.through or previous.verse) + 1
            while (ref.book, line.chapter, step) in RSV_OMITTED:
                step += 1
            if line.verse != step:
                raise ExtractError(
                    f"{ref.raw_citation}: {ref.book} {line.chapter}:{previous.verse} is "
                    f"followed by verse {line.verse}. Refusing a reading with a hole."
                )
        elif line.chapter != previous.chapter + 1 or line.verse != 1:
            raise ExtractError(
                f"{ref.raw_citation}: {ref.book} {previous.chapter}:{previous.verse} is "
                f"followed by {line.chapter}:{line.verse}. Refusing a reading with a hole."
            )
