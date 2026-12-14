"""The fixed order, read from covert's snapshot and checked text by text.

Every text with a 1928 or 1662 original is compared word for word with a
cached copy of that original (rubrics and speaker labels aside). Each
difference must be listed in ALLOWED with its reason: an unexplained
difference fails, and so does an allowance that no longer matches anything.
Texts with no public-domain Prayer Book original are pinned verbatim.
"""

from __future__ import annotations

import collections
import json
from pathlib import Path

import pytest

from daily_office import bcp, covert
from daily_office.build import REQUIRED_ORDINARY

FIXTURES = Path(__file__).resolve().parent / "fixtures"
PAGES = {
    "MP28": "bcp/1928/MP.htm",
    "EP28": "bcp/1928/EP.htm",
    "MP62": "bcp/1662/morning.html",
    "EP62": "bcp/1662/evening.html",
    "EA62": "bcp/1662/easter.html",
}

#: id -> (page, first words, last words, occurrence of the first words,
#: occurrence of the last words after them)
REFERENCES = {
    "confession-bidding": ("MP28", "Let us humbly confess", "unto Almighty God", 1, 1),
    "general-confession": ("MP28", "Almighty and most merciful Father", "glory of thy holy Name. Amen", 1, 1),
    "mp-responsory": ("MP62", "O Lord, open thou our lips", "Lord's Name be praised", 1, 1),
    "ep-responsory": ("EP62", "O Lord, open thou our lips", "Lord's Name be praised", 1, 1),
    "venite": ("MP62", "O come, let us sing unto the Lord", "enter into my rest", 1, 1),
    "jubilate": ("MP28", "O be joyful in the Lord", "from generation to generation", 1, 1),
    "pascha-nostrum": ("EA62", "Christ our passover", "shall all be made alive", 1, 1),
    "te-deum": ("MP28", "We praise thee, O God", "let me never be confounded", 1, 1),
    "benedictus-es": ("MP28", "Blessed art thou, O Lord God of our fathers", "above all for ever", 1, 6),
    "benedicite": ("MP28", "O all ye Works of the Lord", "Holy Ghost praise him and magnify him for ever", 1, 1),
    "benedictus": ("MP28", "Blessed be the Lord God of Israel", "way of peace", 1, 1),
    "magnificat": ("EP28", "My soul doth magnify the Lord", "his seed, for ever", 1, 1),
    "nunc-dimittis": ("EP28", "Lord, now lettest thou", "thy people Israel", 1, 1),
    "apostles-creed": ("MP28", "I believe in God the Father", "life everlasting. Amen", 1, 1),
    "lesser-litany": ("MP62", "Let us pray", "Lord, have mercy upon us", 1, 2),
    "lesser-litany-clergy": ("MP62", "The Lord be with you", "Lord, have mercy upon us", 1, 2),
    "lords-prayer": ("MP28", "Our Father, who art in heaven", "for ever and ever. Amen", 1, 1),
    "mp-suffrages": ("MP62", "O Lord, shew thy mercy upon us", "Holy Spirit from us", 1, 1),
    "ep-suffrages": ("EP62", "O Lord, shew thy mercy upon us", "Holy Spirit from us", 1, 1),
    "collect-peace-mp": ("MP28", "O God, who art the author of peace", "Jesus Christ our Lord. Amen", 1, 1),
    "collect-grace": ("MP28", "O Lord, our heavenly Father, Almighty and everlasting God, who hast safely", "Jesus Christ our Lord. Amen", 1, 1),
    "collect-peace-ep": ("EP28", "O God, from whom all holy desires", "Saviour. Amen", 1, 1),
    "collect-aid": ("EP28", "Lighten our darkness", "Jesus Christ. Amen", 1, 1),
    "chrysostom": ("MP28", "Almighty God, who hast given us grace", "life everlasting. Amen", 1, 1),
    "grace": ("MP28", "The grace of our Lord Jesus Christ", "evermore. Amen", 1, 1),
}  # fmt: skip

SPELLING = "modern spelling, as the 1928 BCP and DW:DO print it"
REFRAIN = (
    "DW:DO's shorter Benedicite: creatures paired two to a verse, the refrain "
    "said once per pair (covert prints the full 1928 form separately as "
    "'Extended')"
)
#: id -> [(our words, the book's words, how many times, why)]
ALLOWED = {
    "general-confession": [
        ("", "and there is no health in us", 1, "DW:DO's text omits the clause, as covert prints it"),
        ("", "miserable offenders", 1, "DW:DO's text omits the phrase, as covert prints it"),
        ("", "o god", 1, "DW:DO: 'Spare thou those who confess their faults'"),
    ],
    "venite": [
        ("show", "shew", 1, SPELLING),
        ("today", "to day", 1, "1662 prints 'To day' as two words"),
    ],
    "pascha-nostrum": [
        ("alleluia", "", 2, "DW:DO's Alleluias, as in the American books"),
        ("", "the", 1, "1928/DW:DO 'Not with old leaven'"),
        ("neither", "nor", 1, "1928/DW:DO 'neither with the leaven of malice'"),
        ("alleluia", "cor v", 1, "1662 prints the citation (1 Cor. v.) where DW:DO has Alleluia"),
        ("alleluia", "rom vi", 1, "1662 prints the citation (Rom. vi.) where DW:DO has Alleluia"),
    ],
    "benedicite": [
        ("", "praise him and magnify him for ever", 19, REFRAIN),
        ("", "yea let it praise him and magnify him for ever", 1, REFRAIN),
        ("ye people of god", "let israel", 1, "DW:DO's shorter Benedicite"),
        ("ye", "", 1, "DW:DO's shorter Benedicite ('O ye Priests')"),
        ("", "and", 1, "'the Father, the Son, and the Holy Ghost'"),
    ],
    "lesser-litany": [
        ("o lord hear our prayer and let our cry come unto thee", "", 1,
         "DW:DO's versicle for a lay officiant, in place of 'The Lord be with you'"),
    ],
    "lords-prayer": [
        ("", "for thine is the kingdom and the power and the glory for ever and ever", 1,
         "said after the Lesser Litany, where 1662 and DW:DO have no doxology"),
    ],
    "mp-suffrages": [("show", "shew", 1, SPELLING), ("state", "king", 1, "American form, as 1928")],
    "ep-suffrages": [("show", "shew", 1, SPELLING), ("state", "king", 1, "American form, as 1928")],
    "collect-grace": [
        ("we", "all our doings", 1, "DW:DO's wording, as covert prints it"),
        ("do always what is", "be", 1, "DW:DO's wording, as covert prints it"),
    ],
    "grace": [
        ("let us bless the lord thanks be to god", "", 1,
         "DW:DO's dismissal before the Grace (covert's Closing)"),
    ],
}  # fmt: skip

#: Texts with no 1928 or 1662 original: DW:DO's own (absolution, exhortation,
#: seasonal invitatories, Marian antiphons), the 1979 BCP's (Phos hilaron and
#: the Songs of Isaiah and Moses, not cached), and texts derived from compared
#: ones by covert's rules. Pinned verbatim in fixtures/ordinary-verbatim.json.
VERBATIM = sorted(
    {
        "absolution", "exhortation", "invitatory-christmas", "invitatory-whitsuntide",
        "invitatory-good-friday", "salvator-mundi", "cantemus-domino", "kyrie-pantokrator",
        "ecce-deus", "surge-illuminare", "phos-hilaron", "alma-redemptoris",
        "alma-redemptoris-christmas", "ave-regina", "regina-coeli", "salve-regina",
        "mp-responsory-alleluia", "ep-responsory-alleluia", "grace-alleluia",
    }
)  # fmt: skip

GLORIA_1928 = (
    "Glory be to the Father, and to the Son, and to the Holy Ghost; As it was in "
    "the beginning, is now, and ever shall be, world without end. Amen."
)


@pytest.fixture(scope="module")
def ordinary(sources):
    return covert.load(sources)


@pytest.fixture(scope="module")
def pages(sources):
    return {key: bcp.flatten(sources / path) for key, path in PAGES.items()}


def said(entry: covert.Ordinary, keep_gloria: bool) -> str:
    return " ".join(line.text for line in entry.lines if keep_gloria or not line.gloria)


def test_every_id_is_checked_one_way_or_the_other(ordinary):
    assert set(REQUIRED_ORDINARY) <= set(ordinary)
    assert set(ordinary) == set(REFERENCES) | set(VERBATIM)
    assert not set(REFERENCES) & set(VERBATIM)


@pytest.mark.parametrize("key", sorted(REFERENCES))
def test_against_the_prayer_book(key, ordinary, pages):
    page, start, end, occurrence, end_occurrence = REFERENCES[key]
    reference = bcp.passage(pages[page], start, end, occurrence, end_occurrence)
    ours = said(ordinary[key], keep_gloria=key.endswith("responsory"))
    found = collections.Counter(bcp.differences(ours, reference))
    allowed = collections.Counter(
        {(a, b): n for a, b, n, _reason in ALLOWED.get(key, [])}
    )
    assert found == allowed


def test_gloria_patri_is_the_1928_text(ordinary):
    for key, entry in ordinary.items():
        gloria = [line.text for line in entry.lines if line.gloria]
        if gloria:
            assert bcp.differences(" ".join(gloria), GLORIA_1928) == [], key


def test_verbatim_texts(ordinary):
    pinned = json.loads((FIXTURES / "ordinary-verbatim.json").read_text(encoding="utf-8"))
    assert sorted(pinned) == VERBATIM
    for key in VERBATIM:
        assert ordinary[key].as_json() == pinned[key], key


def test_marian_antiphons_carry_versicle_response_and_collect(ordinary):
    for key in ("alma-redemptoris", "alma-redemptoris-christmas", "ave-regina",
                "regina-coeli", "salve-regina"):  # fmt: skip
        speakers = [line.speaker for line in ordinary[key].lines]
        assert speakers[-4:] == ["Officiant", "People", "Officiant", "Officiant"], key
        assert ordinary[key].lines[-2].text == "Let us pray."
        assert ordinary[key].lines[-1].text.endswith("Amen.")
    assert ordinary["alma-redemptoris"].lines[-4].text.startswith("The Angel of the Lord")
    assert ordinary["alma-redemptoris-christmas"].lines[-4].text.startswith("After Childbearing")


def test_pointing_and_speakers(ordinary):
    pointed = {k for k, v in ordinary.items() if v.pointed}
    assert {"venite", "jubilate", "benedictus", "magnificat", "nunc-dimittis"} <= pointed
    assert not {"te-deum", "general-confession", "lords-prayer"} & pointed
    assert [l.speaker for l in ordinary["mp-responsory"].lines[:4]] == [
        "Officiant", "People", "Officiant", "People"]  # fmt: skip
    assert ordinary["mp-responsory-alleluia"].lines[-1].text == "Alleluia."
    allowed = {"Officiant", "People", "All", ""}
    assert all(l.speaker in allowed for v in ordinary.values() for l in v.lines)


def test_lesson_announcement_forms(sources):
    scripts = (sources / "covert/include/prayerscripts.js").read_text(encoding="utf-8")
    end, opening = covert.lesson_texts(scripts)
    assert end == "Here endeth the Lesson."
    assert opening == "A Lesson from the "
    table = covert.book_announcements(scripts)
    expected = {
        "Isaiah": "Book of the Prophet Isaiah",
        "Mark": "Holy Gospel according to Saint Mark",
        "1 Corinthians": "First Letter of Saint Paul to the Corinthians",
        "2 John": "Second Letter of John",
        "Sirach": "Book of Ecclesiasticus",
        "Wisdom of Solomon": "Book of Wisdom",
        "The Acts of the Apostles": "Book of the Acts of the Apostles",
        "1 Maccabees": "First Book of Maccabees",
        "Jude": "Letter of Saint Jude",
        "Revelation": "Book of Revelation",
    }
    assert {book: covert.announce_book(book, table) for book in expected} == expected
