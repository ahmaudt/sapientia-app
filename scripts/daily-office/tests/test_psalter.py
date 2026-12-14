"""The 1928 Coverdale psalter, read from justus.anglican.org and corroborated
by a second, independent transcription (prayer.covert.org's) and by the
Little Hours' hand-entered Psalms 120-128."""

from __future__ import annotations

import re
from pathlib import Path

import pytest

from daily_office import psalter

REPO = Path(__file__).resolve().parents[3]


@pytest.fixture(scope="module")
def psalms(sources):
    return psalter.load(sources)


@pytest.fixture(scope="module")
def raw(sources):
    """The justus transcription before errata."""
    return psalter.parse_1928(
        [sources / f"psalter/1928/Psalms{n}.htm" for n in (1, 2, 3)], errata=False
    )


@pytest.fixture(scope="module")
def covert(sources):
    return psalter.parse_covert([sources / f"covert/Psalter/Bk{n}.html" for n in range(1, 6)])


def test_every_psalm_is_present(psalms):
    assert sorted(psalms) == list(range(1, 151))
    assert all(p.latin for p in psalms.values())


def test_verse_counts_match_the_covert_transcription(psalms, covert):
    assert {n: len(p.texts) for n, p in psalms.items()} == {n: len(v) for n, v in covert.items()}
    assert len(psalms[119].texts) == 176
    assert len(psalms[119].sections) == 22


def test_every_word_matches_the_covert_transcription(psalms, covert):
    mismatches = [
        (n, i + 1)
        for n, p in psalms.items()
        for i, (ours, theirs) in enumerate(zip(p.texts, covert[n]))
        if psalter.words(ours) != psalter.words(theirs)
    ]
    assert mismatches == []


@pytest.mark.parametrize("key", sorted(psalter.ERRATA))
def test_each_erratum_is_needed_and_corroborated(key, raw, covert):
    number, verse = key
    found, corrected = psalter.ERRATA[key]
    before = raw[number].texts[verse - 1]
    after = before.replace(found, corrected)
    theirs = covert[number][verse - 1]
    # Needed: without it the justus text disagrees with covert's, in words or
    # in its single pause; with it they agree.
    assert psalter.words(before) != psalter.words(theirs) or before.count("*") != 1
    assert psalter.words(after) == psalter.words(theirs)
    assert after.count("*") == 1


def test_verse_format(psalms):
    for n, p in psalms.items():
        verses = p.verses
        assert not re.match(r"^\d", verses[0]), n
        assert re.match(r"^(?:[AIO] )?[A-Z][A-Z'’]+\b", verses[0]), (n, verses[0][:30])
        for i, verse in enumerate(verses[1:], start=2):
            assert verse.startswith(f"{i} "), (n, i)
        for i, text in enumerate(p.texts, start=1):
            assert text.count(" * ") == 1, (n, i, text)
            assert not re.search(r"\d|<|>|&\w+;", text), (n, i, text)


# The 1662 psalter numbers these psalms' verses differently (the 1928 American
# book follows the Great Bible's divisions here; covert's 1928 agrees with it).
EDITION_COUNT_DIFFERENCES = {14: (8, 11), 19: (14, 15), 45: (17, 18), 58: (11, 10),
                             71: (23, 22), 73: (28, 27), 89: (51, 50), 104: (36, 35)}  # fmt: skip


def test_counts_against_1662_differ_only_where_the_editions_do(psalms, sources):
    counts_1662 = psalter.verse_counts_1662(
        [sources / f"psalter/1662/psalms_{n}.html" for n in range(1, 6)]
    )
    assert sorted(counts_1662) == list(range(1, 151))
    differences = {
        n: (len(p.texts), counts_1662[n])
        for n, p in psalms.items()
        if len(p.texts) != counts_1662[n]
    }
    assert differences == EDITION_COUNT_DIFFERENCES


def test_little_hours_psalms_match(psalms):
    """scripts/liturgy/offices-data.js carries Psalms 120-128 as the app
    already shows them; the edition decision rests on these agreeing."""
    js = (REPO / "scripts/liturgy/offices-data.js").read_text(encoding="utf-8")
    entries = re.findall(r'num: "Psalm (\d+)", latin: "[^"]*", verses: \[(.*?)\]', js, re.S)
    assert len(entries) >= 9
    for number, body in entries:
        ours = psalms[int(number)].verses
        theirs = re.findall(r'"((?:[^"\\]|\\.)*)"', body)
        assert len(theirs) == len(ours), number
        for a, b in zip(ours, theirs):
            assert psalter.words(a) == psalter.words(b), (number, a, b)
