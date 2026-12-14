"""Per-day choices, against the rubrics covert prints with each text.

Expected values come from the rubric wording and the DW:DO calendar (Easter
2027 is 28 March), not from the code under test.
"""

from __future__ import annotations

import datetime as dt

import pytest

from daily_office import rules

d = dt.date


def cal(y, m, day):
    return rules.calendar(d(y, m, day))


def test_easter():
    assert rules.easter(2027) == d(2027, 3, 28)
    assert rules.easter(2026) == d(2026, 4, 5)
    assert rules.easter(2028) == d(2028, 4, 16)


@pytest.mark.parametrize(
    ("date", "season", "octave", "holy"),
    [
        (d(2026, 11, 29), "Advent", "", 0),
        (d(2026, 12, 25), "Christmas", "Christmas", 0),
        (d(2027, 1, 1), "Christmas", "Christmas", 0),
        (d(2027, 1, 2), "Christmas", "", 0),
        (d(2027, 1, 6), "Epiphany", "", 0),  # 6 January 2027 is a Wednesday
        (d(2027, 1, 24), "Pre-Lent", "", 0),  # Septuagesima
        (d(2027, 2, 10), "Lent", "", 0),  # Ash Wednesday
        (d(2027, 3, 14), "Lent", "", 1),  # Passion Sunday
        (d(2027, 3, 21), "Holy Week", "", 2),  # Palm Sunday
        (d(2027, 3, 24), "Holy Week", "", 3),
        (d(2027, 3, 25), "Holy Week", "", 4),  # Maundy Thursday
        (d(2027, 3, 26), "Good Friday", "", 4),
        (d(2027, 3, 27), "Good Friday", "", 4),  # Holy Saturday
        (d(2027, 3, 28), "Eastertide", "Easter", 0),
        (d(2027, 4, 4), "Eastertide", "Easter", 0),  # Low Sunday
        (d(2027, 4, 5), "Eastertide", "", 0),
        (d(2027, 5, 6), "Ascensiontide", "", 0),
        (d(2027, 5, 16), "Whitsuntide", "Pentecost", 0),
        (d(2027, 5, 23), "Trinity", "", 0),
        (d(2027, 11, 28), "Advent", "", 0),
    ],
)
def test_calendar(date, season, octave, holy):
    c = rules.calendar(date)
    assert (c.season, c.octave, c.holy_passion) == (season, octave, holy)


@pytest.mark.parametrize(
    ("date", "rank", "title", "expected"),
    [
        (d(2026, 12, 15), "", "Advent Feria", "venite"),
        (d(2026, 12, 8), "Solemnity HDO", "IMMACULATE CONCEPTION", "jubilate"),
        (d(2027, 2, 2), "Feast", "PRESENTATION OF THE LORD", "jubilate"),
        (d(2026, 12, 25), "Solemnity", "NATIVITY OF THE LORD", "invitatory-christmas"),
        (d(2027, 3, 26), "", "Good Friday", "invitatory-good-friday"),
        (d(2027, 3, 28), "Solemnity", "EASTER DAY", "pascha-nostrum"),
        (d(2027, 4, 4), "", "LOW SUNDAY", "pascha-nostrum"),
        (d(2027, 4, 11), "", "SECOND SUNDAY OF EASTER", "jubilate"),
        (d(2027, 4, 12), "", "Easter Feria", "venite"),
        (d(2027, 5, 16), "Solemnity", "WHITSUNDAY", "invitatory-whitsuntide"),
    ],
)
def test_invitatory(date, rank, title, expected):
    assert rules.invitatory(rules.calendar(date), rank, title) == expected


@pytest.mark.parametrize(
    ("date", "te_deum", "expected"),
    [
        (d(2026, 12, 13), True, "te-deum"),
        (d(2027, 2, 21), False, "salvator-mundi"),  # Lent Sunday
        (d(2027, 3, 16), False, "salvator-mundi"),  # Passion week
        (d(2027, 4, 15), False, "cantemus-domino"),  # Eastertide Thursday
        (d(2026, 12, 15), False, "benedicite"),  # Tuesday
        (d(2027, 2, 12), False, "kyrie-pantokrator"),  # Lent Friday
        (d(2026, 12, 7), False, "ecce-deus"),  # Advent Monday, odd day
        (d(2026, 12, 14), False, "benedictus-es"),  # Advent Monday, even day
        (d(2026, 12, 16), False, "surge-illuminare"),  # Advent Wednesday
        (d(2027, 6, 2), False, "benedictus-es"),  # Trinity Wednesday
    ],
)
def test_first_canticle(date, te_deum, expected):
    assert rules.mp_canticles(rules.calendar(date), te_deum) == [expected, "benedictus"]


@pytest.mark.parametrize(
    ("date", "expected"),
    [
        (d(2026, 11, 28), "alma-redemptoris"),  # eve of Advent Sunday
        (d(2026, 12, 23), "alma-redemptoris"),  # Angelus prayer in Advent
        (d(2026, 12, 24), "alma-redemptoris-christmas"),  # First Evensong of Christmas
        (d(2027, 2, 2), "alma-redemptoris-christmas"),  # through Candlemas
        (d(2027, 2, 3), "ave-regina"),  # after Candlemas
        (d(2027, 3, 24), "ave-regina"),  # through Wednesday in Holy Week
        (d(2027, 3, 25), None),  # the Triduum
        (d(2027, 3, 27), None),
        (d(2027, 3, 28), "regina-coeli"),
        (d(2027, 5, 21), "regina-coeli"),
        (d(2027, 5, 22), "salve-regina"),  # First Evensong of Trinity Sunday
        (d(2027, 11, 26), "salve-regina"),
        (d(2027, 11, 27), "alma-redemptoris"),  # eve of Advent Sunday 2027
    ],
)
def test_marian_antiphon(date, expected):
    assert rules.marian_antiphon(rules.calendar(date)) == expected


def test_phos_hilaron_and_gloria_in_holy_week():
    assert rules.phos_hilaron(cal(2027, 3, 24))
    assert not rules.phos_hilaron(cal(2027, 3, 25))
    assert rules.gloria_patri(cal(2027, 3, 13)) == "said"
    assert rules.gloria_patri(cal(2027, 3, 14)) == "omittedFromResponsories"
    assert rules.gloria_patri(cal(2027, 3, 25)) == "omitted"
    assert rules.gloria_patri(cal(2027, 3, 28)) == "said"


def test_closing_alleluia():
    assert rules.closing_alleluia(cal(2027, 3, 28))
    assert rules.closing_alleluia(cal(2027, 4, 4))
    assert not rules.closing_alleluia(cal(2027, 4, 5))
    assert rules.closing_alleluia(cal(2027, 5, 16))
    assert not rules.closing_alleluia(cal(2027, 5, 17))


def test_collect_date():
    assert rules.collect_date(d(2026, 12, 12), True) == d(2026, 12, 13)
    assert rules.collect_date(d(2026, 12, 13), False) == d(2026, 12, 13)


def test_evening_canticles():
    assert rules.ep_canticles(cal(2027, 6, 2)) == ["magnificat", "nunc-dimittis"]
