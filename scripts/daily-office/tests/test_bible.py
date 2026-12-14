"""The RSV-2CE index on the chapters the Office cites and the copied St. Bede
reader got wrong. Needs the ePub (DAILY_OFFICE_BIBLE_EPUB)."""

from __future__ import annotations

import datetime as dt

import pytest

from daily_office import bible, citation, extract

pytestmark = pytest.mark.integration


def numbers(index, book, chapter):
    return [v.verse for v in index.chapter(book, chapter)]


@pytest.mark.parametrize("key", sorted(extract.RSV_OMITTED))
def test_omitted_verses_are_absent_and_the_text_runs_on(index, key):
    book, chapter, verse = key
    present = set(numbers(index, book, chapter))
    assert verse not in present
    assert verse - 1 in present or (book, chapter, verse - 1) in extract.RSV_OMITTED or verse == 1
    assert verse + 1 in present or (book, chapter, verse + 1) in extract.RSV_OMITTED


@pytest.mark.parametrize(
    ("book", "chapter", "last"),
    [
        ("Isaiah", 10, 34),  # poetry continuation once numbered "10"
        ("2 Kings", 1, 18),  # toc anchor for chapter 2 lands at 2:13
        ("2 Kings", 2, 25),
        ("2 Kings", 19, 37),  # white spacer digits "22"
        ("Genesis", 7, 24),  # opening marker reads "7"
        ("1 Samuel", 31, 13),
        ("Job", 3, 26),  # white spacer "0"
        ("Daniel", 3, 30),  # Hebrew 1-30 once the Song is set apart
        ("1 Maccabees", 13, 53),  # 13:52's marker is empty in the ePub
        ("Matthew", 5, 48),  # 5:4's marker is empty in the ePub
        ("1 Corinthians", 16, 24),  # 16:23 is printed "1"
    ],
)
def test_repaired_chapters_number_straight_through(index, book, chapter, last):
    got = numbers(index, book, chapter)
    assert got == list(range(1, last + 1))


def test_repairs_put_the_words_where_they_belong(index):
    def verse(book, chapter, number):
        return next(v.text for v in index.chapter(book, chapter) if v.verse == number)

    assert verse("2 Kings", 2, 1).startswith("Now when the LORD was about to take")
    assert verse("2 Kings", 2, 13).startswith("And he took up the coat")
    assert verse("1 Maccabees", 13, 52).startswith("And Simon decreed")
    assert not verse("1 Maccabees", 13, 51).endswith("decreed")
    assert verse("Matthew", 5, 4).startswith("“Blessed are those who mourn")
    assert verse("1 Corinthians", 16, 23).startswith("The grace of the Lord Jesus")
    assert verse("Job", 3, 2) == "And Job said:"
    assert "*" not in verse("2 Corinthians", 4, 7)


def test_joined_verses(index):
    seven = next(v for v in index.chapter("James", 1) if v.verse == 7)
    assert seven.through == 8
    assert seven.text.startswith("For that person must not suppose")


def test_song_of_the_three_is_its_own_text(index):
    song = index.chapter(bible.SONG_OF_THREE, 1)
    assert [v.verse for v in song] == list(range(1, 69))
    assert song[28].text.startswith("“Blessed are you, O Lord, God of our fathers")
    hebrew = index.chapter("Daniel", 3)
    assert hebrew[23].text.startswith("Then King Nebuchadnez")


def test_a_range_with_a_hole_is_refused():
    ref = citation.Ref("Isaiah", "Is", [citation.VerseRange(13, 1, 14, 2)], "Is 13:1-14:2")
    lines = [extract.Line(13, n, "x") for n in (1, 2, 4)]
    with pytest.raises(extract.ExtractError, match="hole"):
        extract._check_runs(ref, lines)
    across = [extract.Line(13, 22, "x"), extract.Line(14, 2, "x")]
    with pytest.raises(extract.ExtractError, match="hole"):
        extract._check_runs(ref, across)
    whole = [extract.Line(13, 22, "x"), extract.Line(14, 1, "x"), extract.Line(14, 2, "x")]
    extract._check_runs(ref, whole)


def test_a_verse_the_rsv_omits_is_not_a_hole():
    ref = citation.Ref("Mark", "Mk", [citation.VerseRange(9, 43, 9, 48)], "Mk 9:43-48")
    lines = [extract.Line(9, n, "x") for n in (43, 45, 47, 48)]
    extract._check_runs(ref, lines)
