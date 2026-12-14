"""Lesson citations in the Office's own shapes, all taken from the Ordo."""

from __future__ import annotations

import datetime as dt

import pytest

from daily_office import citation, office
from daily_office.citation import END, VerseRange

D = dt.date(2027, 1, 1)


def spans(text):
    ref = citation.parse_citation(text, D)
    return ref.book, [
        (r.start_chapter, r.start_verse, r.end_chapter, r.end_verse) for r in ref.ranges
    ]


@pytest.mark.parametrize(
    ("text", "book", "expected"),
    [
        ("Is 3:1-15", "Isaiah", [(3, 1, 3, 15)]),
        ("Is 4:2-end", "Isaiah", [(4, 2, 4, END)]),
        ("Is 11:10-12:end", "Isaiah", [(11, 10, 12, END)]),
        ("Is 35", "Isaiah", [(35, None, 35, None)]),
        ("Is 13:1-14:2", "Isaiah", [(13, 1, 14, 2)]),
        ("2 Chr 5:6-10, 13-6:2", "2 Chronicles", [(5, 6, 5, 10), (5, 13, 6, 2)]),
        ("Ex 1:1-14, 22-2:10", "Exodus", [(1, 1, 1, 14), (1, 22, 2, 10)]),
        ("Jb 4:1, 5:6-end", "Job", [(4, 1, 4, 1), (5, 6, 5, END)]),
        ("Eccl 11 & 12", "Ecclesiastes", [(11, None, 11, None), (12, None, 12, None)]),
        ("Mal 3:1-6 & 4", "Malachi", [(3, 1, 3, 6), (4, None, 4, None)]),
        ("1 Cor 10:1-13 (14-24)", "1 Corinthians", [(10, 1, 10, 13)]),
        ("Gn 43:1-15(16-26), 27-end", "Genesis", [(43, 1, 43, 15), (43, 27, 43, END)]),
        ("Jude", "Jude", [(1, None, 1, None)]),
        ("Jude 1-16", "Jude", [(1, 1, 1, 16)]),
        ("Phlm", "Philemon", [(1, None, 1, None)]),
        ("Sir 14:20-end", "Sirach", [(14, 20, 14, END)]),
        ("Wis 9:1-12", "Wisdom of Solomon", [(9, 1, 9, 12)]),
        ("1 Mc 13:41-end, 14:4-15", "1 Maccabees", [(13, 41, 13, END), (14, 4, 14, 15)]),
        ("Bar 4:21-27", "Baruch", [(4, 21, 4, 27)]),
        ("Tb 1", "Tobit", [(1, None, 1, None)]),
    ],
)
def test_office_citation_shapes(text, book, expected):
    assert spans(text) == (book, expected)


def test_or_takes_the_first_and_keeps_the_other():
    ref = citation.parse_citation("Ez 47:1-12 or Sir 14:20-end", D)
    assert ref.book == "Ezekiel"
    assert ref.alternative == "Sir 14:20-end"


def test_song_of_the_three_reads_the_song():
    ref = citation.song_of_the_three(
        "Dn 3:29-37 (Song of the Three Children 29-37) or Ez 1:4-5,26-end"
    )
    assert ref.book == citation.SONG_OF_THREE_BOOK
    assert ref.ranges == [VerseRange(1, 29, 1, 37)]
    assert ref.alternative == "Ez 1:4-5,26-end"
    assert citation.song_of_the_three("Dn 3:1-18") is None


def test_every_lesson_in_coverage_parses(ordo_2027):
    from daily_office.build import FIRST, parse_lesson

    seen = 0
    for date, entry in ordo_2027.items():
        if date < FIRST:
            continue
        found = office.day_office(entry.rows)
        for row in (found.mp, found.ep):
            for lesson in office.split_lessons(row.lessons):
                assert isinstance(parse_lesson(lesson, date), citation.Ref), lesson
                seen += 1
    assert seen == 4 * (dt.date(2027, 12, 31) - FIRST).days + 4
