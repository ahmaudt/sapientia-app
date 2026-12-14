"""Office rows and psalm cells, from real Ordo rows."""

from __future__ import annotations

import datetime as dt

import pytest

from daily_office import office, psalter


@pytest.fixture(scope="module")
def counts(sources):
    return {n: len(p.texts) for n, p in psalter.load(sources).items()}


def day(ordo, y, m, d):
    return office.day_office(ordo[dt.date(y, m, d)].rows)


def test_plain_weekday(ordo_2026):
    found = day(ordo_2026, 2025, 12, 1)
    assert (found.mp.office, found.mp.kind) == ("MP", "")
    assert (found.ep.office, found.ep.kind) == ("EP", "")
    assert found.mp.psalms and found.mp.lessons and found.ep.psalms and found.ep.lessons
    assert not found.first_evensong


def test_first_evensong_reads_the_unlabelled_row(ordo_2026):
    """2025-12-06, Saturday: "EP 1 | of The Second Sunday of Advent", then an
    unlabelled "Pss: | ... | Lessons: | ..." row."""
    saturday = day(ordo_2026, 2025, 12, 6)
    assert saturday.ep.kind == "1"
    assert saturday.first_evensong
    assert "Second Sunday of Advent" in saturday.ep.of
    assert "♦" in saturday.ep.lessons
    sunday = day(ordo_2026, 2025, 12, 7)
    assert sunday.ep.kind == "2"
    assert "Te Deum" in sunday.mp.notes


def test_cathedral_rows_are_set_aside(ordo_2026):
    """2026-02-14: the Cathedral keeps its dedication; elsewhere it is a feria."""
    found = day(ordo_2026, 2026, 2, 14)
    assert found.set_aside and all(r.local for r in found.set_aside)
    assert found.mp.psalms not in {r.psalms for r in found.set_aside}
    eve = day(ordo_2026, 2026, 2, 13)
    assert [(r.office, r.kind) for r in eve.set_aside] == [("EP", "1")]


def test_note_before_the_office_is_not_a_local_block(ordo_2027):
    """2027-02-15: "❖ At the Cathedral, the Dedication is celebrated as a
    Solemnity. Elsewhere ... as a Feast." precedes the only MP and EP."""
    found = day(ordo_2027, 2027, 2, 15)
    assert found.mp.psalms == "132"
    assert found.set_aside == []


def test_usa_rows_are_kept_and_canada_set_aside(ordo_2026):
    found = day(ordo_2026, 2026, 8, 29)
    assert found.mp.region == "USA" and found.ep.region == "USA"
    assert {r.region for r in found.set_aside} == {"Can"}
    september = day(ordo_2026, 2026, 9, 26)
    assert found.ep.kind == "1" or september.ep.kind == "1"
    assert all(r.region == "Can" for r in september.set_aside)


def test_every_day_of_both_ordos_reads(ordo_2026, ordo_2027):
    for ordo in (ordo_2026, ordo_2027):
        for date, entry in ordo.items():
            found = office.day_office(entry.rows)
            assert found.mp.psalms and found.ep.psalms, date
            assert len(office.split_lessons(found.mp.lessons)) == 2, date
            assert len(office.split_lessons(found.ep.lessons)) == 2, date


@pytest.mark.parametrize(
    ("cell", "expected"),
    [
        ("1-3", [(1,), (2,), (3,)]),
        ("4, 7", [(4,), (7,)]),
        ("122,127,147", [(122,), (127,), (147,)]),
        ("18:I", [(18, 1, 20)]),
        ("18:II", [(18, 21, 51)]),
        ("107:II, 108", [(107, 33, 43), (108,)]),
        ("69:I", [(69, 1, 21)]),
        ("119:I-III", [(119, 1, 24)]),
        ("119:XIX-XXII", [(119, 145, 176)]),
        ("139:1-11", [(139, 1, 11)]),
        ("78:1-8,19-30", [(78, 1, 8), (78, 19, 30)]),
        ("146-147", [(146,), (147,)]),
        ("33 or 48, 122", [(33,)]),
    ],
)
def test_psalm_cells(cell, expected, counts):
    parsed = office.parse_psalms(cell, counts)
    got = [(r.psalm,) if r.start is None else (r.psalm, r.start, r.end) for r in parsed.refs]
    assert got == expected


def test_optional_psalm_is_kept_and_flagged(counts):
    parsed = office.parse_psalms("94-(95)", counts)
    assert [r.psalm for r in parsed.refs] == [94, 95]
    assert parsed.refs[1].unless_invitatory


def test_or_keeps_the_alternative(counts):
    parsed = office.parse_psalms("111, 127, 147 or 110, 113, 122", counts)
    assert parsed.alternative == "110, 113, 122"


@pytest.mark.parametrize("cell", ["151", "18:III", "139:1-99", "Ps 1"])
def test_bad_cells_raise(cell, counts):
    with pytest.raises(office.OfficeError):
        office.parse_psalms(cell, counts)


def test_every_psalm_cell_in_both_ordos_parses(ordo_2026, ordo_2027, counts):
    for ordo in (ordo_2026, ordo_2027):
        for entry in ordo.values():
            found = office.day_office(entry.rows)
            for row in (found.mp, found.ep):
                assert office.parse_psalms(row.psalms, counts).refs
