"""Per-day choices of the fixed order: invitatory, canticles, Marian antiphon.

The Ordo names each day's psalms and lessons, and marks the Te Deum, but says
nothing about which invitatory or which canticle after the first lesson. Those
follow DW:DO's rubrics, which this module takes from prayer.covert.org -- the
approved DW:DO implementation -- as its JavaScript applies them. Each rule cites
the code it comes from; the cached copies are under sources/covert/:

* ``properCalcs()`` / ``checkcalendar()`` in include/prayerscripts.js -- the
  seasons, octaves and Holy Week, ported in :func:`calendar`;
* the invitatory chain in index.html ("Change 3.5": GOOD FRIDAY, Octave ==
  "Easter", "Pentecost", "Christmas", then Feast/Solemnity/Eastertide Sunday);
* the first-canticle chain in index.html (``FirstCanticle == "TeDeum" || ...``);
* ``EveningHymn`` in properCalcs() and the ``AlmaRedemptorisMater`` script in
  index.html for the Marian antiphon and its versicle and collect;
* ``if (HolyPassionValue<4)`` around the Phos hilaron in index.html.

One deliberate departure: the Te Deum is taken from the **Ordo's own "Te Deum"
mark**, not from covert's rule, because the Ordo is the primary source. Where
the two disagree the build reports it (``te_deum_disagreements``).
"""

from __future__ import annotations

import datetime as dt
from dataclasses import dataclass

DAY = dt.timedelta(days=1)


def easter(year: int) -> dt.date:
    """Gregorian Easter (prayerscripts.js ``Easter()``, the same algorithm)."""
    a = year % 19
    b, c = divmod(year, 100)
    d, e = divmod(b, 4)
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, k = divmod(c, 4)
    ell = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * ell) // 451
    month, day = divmod(h + ell - 7 * m + 114, 31)
    return dt.date(year, month, day + 1)


def _js_weekday(date: dt.date) -> int:
    """JavaScript getDay(): Sunday 0 ... Saturday 6."""
    return (date.weekday() + 1) % 7


@dataclass(frozen=True)
class Calendar:
    """What properCalcs() works out for a date."""

    date: dt.date
    season: str
    octave: str  # "", "Christmas", "Easter", "Pentecost"
    holy_passion: int  # covert's HolyPassionValue: 0 none, 1 Passion Week,
    # 2 Palm Sunday, 3 Holy Mon-Wed, 4 Maundy Thursday to Holy Saturday
    evening_season: str  # set only on the eve of a season
    easter: dt.date
    trinity: dt.date
    maundy: dt.date
    candlemas: dt.date

    @property
    def weekday(self) -> str:
        return self.date.strftime("%A")

    @property
    def eastertide(self) -> bool:
        """prayerscripts.js ``eastertide()``: Ascensiontide counts too."""
        return self.season in ("Eastertide", "Ascensiontide")

    @property
    def good_friday(self) -> bool:
        return self.date == self.easter - 2 * DAY


def calendar(date: dt.date) -> Calendar:
    """Port of prayerscripts.js ``properCalcs()`` / ``checkcalendar()``."""
    year = date.year
    epiphany = dt.date(year, 1, 6)
    weekday = _js_weekday(epiphany)
    if weekday != 0:  # moved to the Sunday between 2 and 8 January
        epiphany = dt.date(year, 1, (6 if weekday < 5 else 13) - weekday)
    epiphany2 = dt.date(year, 1, 20)
    epiphany2 -= _js_weekday(epiphany2) * DAY
    candlemas = dt.date(year, 2, 2)
    easter_day = easter(year)
    septuagesima = easter_day - 63 * DAY
    ash_wednesday = easter_day - 46 * DAY
    passion_sunday = easter_day - 14 * DAY
    palm_sunday = easter_day - 7 * DAY
    maundy = easter_day - 3 * DAY
    ascension = easter_day + 39 * DAY
    whitsunday = easter_day + 49 * DAY
    trinity = easter_day + 56 * DAY
    christmas = dt.date(year, 12, 25)
    weekday = _js_weekday(christmas)
    advent = christmas - (21 + (7 if weekday == 0 else weekday)) * DAY

    def eve(day: dt.date) -> bool:
        return day - date == DAY

    octave = ""
    evening_season = ""
    holy_passion = 0

    if date < epiphany:
        season = "Christmas"
        if date.day == 1:
            octave = "Christmas"
        if eve(epiphany):
            evening_season = "Epiphany"
    elif date < septuagesima:
        season = "Epiphany"
        if eve(septuagesima):
            evening_season = "Pre-Lent"
    elif date < ash_wednesday:
        season = "Pre-Lent"
        if eve(ash_wednesday):
            evening_season = "Lent"
    elif date < palm_sunday:
        season = "Lent"
        if date >= passion_sunday:
            holy_passion = 1
            if eve(palm_sunday):
                evening_season = "Lent"
    elif date < easter_day:
        holy_passion = 4
        if date > maundy:
            season = "Good Friday"  # and Holy Saturday
        else:
            season = "Holy Week"
            if date != maundy:
                holy_passion = 2 if date == palm_sunday else 3
    elif date < ascension:
        season = "Eastertide"
        if date >= easter_day and (date - easter_day).days <= 7:
            octave = "Easter"
        if eve(ascension):
            evening_season = "Ascensiontide"
    elif date < whitsunday:
        season = "Ascensiontide"
        if eve(whitsunday):
            evening_season = "Whitsuntide"
    elif date < trinity:
        season = "Whitsuntide"
        octave = "Pentecost"
        if eve(trinity):
            evening_season = "Trinity"
    elif date < advent:
        season = "Trinity"
        if date != trinity and eve(advent):
            evening_season = "Advent"
    elif date < christmas:
        season = "Advent"
        if eve(christmas):
            evening_season = "Christmas"
    else:
        season = "Christmas"
        octave = "Christmas"

    return Calendar(
        date, season, octave, holy_passion, evening_season,
        easter_day, trinity, maundy, candlemas,
    )  # fmt: skip


def is_feast(rank: str, title: str) -> bool:
    """covert tests its day title for "Feast"/"Solemnity"; the Ordo parser
    lifts those words into the rank, so both are read."""
    text = f"{rank} {title}".lower()
    return "feast" in text or "solemnity" in text


def invitatory(cal: Calendar, rank: str, title: str) -> str:
    """index.html, "Change 3.5": the Venite / Jubilate Deo choice."""
    if cal.good_friday:
        return "invitatory-good-friday"
    if cal.octave == "Easter":  # Easter Day through Low Sunday
        return "pascha-nostrum"
    if cal.octave == "Pentecost":
        return "invitatory-whitsuntide"
    if cal.octave == "Christmas":
        return "invitatory-christmas"
    if is_feast(rank, title) or (cal.weekday == "Sunday" and cal.eastertide):
        return "jubilate"
    return "venite"


def covert_te_deum(cal: Calendar, rank: str, title: str) -> bool:
    """covert's own Te Deum rule, kept only to report where the Ordo differs."""
    return (
        (
            cal.weekday == "Sunday"
            and "Lent" not in cal.season
            and "PALM" not in title.upper()
        )
        or is_feast(rank, title)
        or cal.octave != ""
    )


def first_canticle(cal: Calendar, ordo_te_deum: bool) -> str:
    """The canticle after the first lesson at Morning Prayer.

    The Te Deum when the Ordo marks it; otherwise covert's chain from its
    second branch on (index.html, ``FirstCanticle == "SalvatorMundi" || ...``).
    """
    if ordo_te_deum:
        return "te-deum"
    weekday = cal.weekday
    if (cal.season == "Lent" and weekday == "Sunday") or cal.holy_passion > 0:
        return "salvator-mundi"
    if cal.eastertide and weekday == "Thursday":
        return "cantemus-domino"
    if weekday in ("Tuesday", "Saturday"):
        return "benedicite"
    if cal.season in ("Lent", "Pre-Lent") and weekday in ("Wednesday", "Friday"):
        return "kyrie-pantokrator"
    if cal.date.day % 2 == 1 and cal.season in ("Advent", "Lent") and weekday == "Monday":
        return "ecce-deus"
    if cal.season == "Advent" and weekday == "Wednesday":
        return "surge-illuminare"
    return "benedictus-es"


def mp_canticles(cal: Calendar, ordo_te_deum: bool) -> list[str]:
    return [first_canticle(cal, ordo_te_deum), "benedictus"]


def ep_canticles(cal: Calendar) -> list[str]:
    """Magnificat and Nunc dimittis every day: covert's ``switchtoNunc()`` is
    the default; its weekday canticles replace the Nunc dimittis only "if
    Compline is to follow"."""
    return ["magnificat", "nunc-dimittis"]


def marian_antiphon(cal: Calendar) -> str | None:
    """properCalcs() ``EveningHymn``, plus the Alma Redemptoris versicle and
    collect choice in index.html (Advent's Angelus prayer until 23 December,
    the Inviolate prayer from First Evensong of Christmas to Candlemas).
    None from Maundy Thursday to Holy Saturday: covert says none in the
    Triduum."""
    date = cal.date

    def eve(day: dt.date) -> bool:
        return day - date == DAY

    if (
        cal.evening_season == "Advent"
        or cal.season in ("Advent", "Christmas")
        or date <= cal.candlemas
    ):
        advent = date.month == 11 or (date.month == 12 and date.day < 24)
        return "alma-redemptoris" if advent else "alma-redemptoris-christmas"
    if date < cal.maundy:
        return "ave-regina"
    if cal.easter <= date < cal.trinity and not eve(cal.trinity):
        return "regina-coeli"
    if date >= cal.trinity or eve(cal.trinity):
        return "salve-regina"
    return None


def phos_hilaron(cal: Calendar) -> bool:
    """index.html: ``if (HolyPassionValue<4)`` -- omitted Maundy Thursday to
    Holy Saturday, otherwise printed (it "may be sung or said")."""
    return cal.holy_passion < 4


def collect_date(date: dt.date, first_evensong: bool) -> dt.date:
    """At First Evensong the Collect is the following day's."""
    return date + DAY if first_evensong else date


def gloria_patri(cal: Calendar) -> str:
    """prayerscripts.js ``checkGloria()``: from Passion Sunday the Gloria Patri
    is omitted from the invitatory psalm and the responsories; from Maundy
    Thursday it is omitted throughout the service.

    "said" | "omittedFromResponsories" | "omitted"
    """
    if cal.holy_passion > 3:
        return "omitted"
    if cal.holy_passion > 0:
        return "omittedFromResponsories"
    return "said"


def closing_alleluia(cal: Calendar) -> bool:
    """prayerscripts.js ``ClosingAlleluia``: "Let us bless the Lord. Alleluia.
    Alleluia." in the Easter Octave and on Whitsunday."""
    return cal.octave == "Easter" or (cal.season == "Whitsuntide" and cal.weekday == "Sunday")
