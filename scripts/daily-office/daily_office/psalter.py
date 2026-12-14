"""Read the Coverdale psalter of the 1928 American Book of Common Prayer.

The edition is the 1928 American BCP, not the 1662. Every one of the 59 psalm
verses already in the app (scripts/liturgy/offices-data.js, Psalms 120-128,
taken from the approved DW:DO implementation) matches the 1928 text word for
word; 13 of them do not match the 1662, and four of those are wording rather
than typography -- 1928 "Meshech", "swallowed us up alive", "the sceptre of
the ungodly shall not abide upon the lot", "seat of judgment" against 1662
"Mesech", "swallowed us up quick", "the rod of the ungodly cometh not into the
lot", "seat of judgement". The 1928 also carries the asterisk pause the
offices print, where the 1662 uses a colon.

The source is the justus.anglican.org transcription of the 1928 psalter, a
two-column page whose right column holds variant readings ("Mesech until
1928") and whose text carries footnote superscripts. Both are dropped, along
with the day headings ("The Twenty-seventh Day. Morning Prayer.") and the page
furniture. What is left is read psalm by psalm; verse numbers are found in
sequence, never by pattern alone, so a stray number cannot start a verse.

Psalm 119 is printed in 22 sections ("II. In quo corrigit?") whose first verse
carries no number; it is read section by section.
"""

from __future__ import annotations

import html as html_module
import re
from dataclasses import dataclass, field
from pathlib import Path

ROMAN = [
    "I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X", "XI",
    "XII", "XIII", "XIV", "XV", "XVI", "XVII", "XVIII", "XIX", "XX", "XXI", "XXII",
]  # fmt: skip

NOTES_COLUMN_RE = re.compile(r'<td width="200"[^>]*>.*?</td>', re.S | re.I)
SUP_RE = re.compile(r"<sup>.*?</sup>", re.S | re.I)
BREAK_RE = re.compile(r"<(?:br|/?p|/?div|/td|/?tr)\b[^>]*>", re.I)
TAG_RE = re.compile(r"<[^>]+>")
HEADING_RE = re.compile(r"\bPsalm\s+(\d+)\.\s+")
_ORDINALS = (
    "First|Second|Third|Fourth|Fifth|Sixth|Seventh|Eighth|Ninth|Tenth|Eleventh|"
    "Twelfth|Thirteenth|Fourteenth|Fifteenth|Sixteenth|Seventeenth|Eighteenth|"
    "Nineteenth|Twentieth|Twenty-\\w+|Thirtieth"
)
#: Day and book headings interleaved with the text. The page drops their full
#: stops in places ("The Thirtieth Day Morning Prayer"), so the stops are
#: optional; the ordinal word and the capitals keep them off scripture.
FURNITURE_RES = [
    re.compile(rf"(?:The\s+)?\b(?:{_ORDINALS})\s+Day\b\.?\s*"),
    re.compile(r"\b(?:Evening|Morning)\s+Prayer\b\.?\s*"),
    re.compile(r"\bBOOK\s+[IV]+\.\s*"),
    re.compile(r"\s*The End of the Psalter\.\s*"),
]

#: Defects in the justus.anglican.org transcription, each corroborated by
#: prayer.covert.org's independent transcription of the same 1928 psalter
#: (tests/test_psalter.py proves every one is needed and that, once applied,
#: the two copies agree word for word). (psalm, verse) -> (found, corrected).
ERRATA: dict[tuple[int, int], tuple[str, str]] = {
    (18, 28): ("in adversity, and shalt", "in adversity, * and shalt"),
    (29, 4): ("LORDd", "LORD"),
    (47, 1): ("CLAP your hands", "O CLAP your hands"),
    (105, 1): ("GIVE thanks", "O GIVE thanks"),
    (109, 21): ("helpless and poor, ~", "helpless and poor, *"),
    (119, 1): ("in the way, and walk", "in the way, * and walk"),
    (147, 1): ("PRAISE the LORD, for", "O PRAISE the LORD, for"),
}
#: The navigation footer that closes each page.
FOOTER_RE = re.compile(r"(?:Psalms\s+)?(?:\d+-\d+;?\s*)+Return to the U\. S\..*$", re.S)
#: The first word of a psalm or section, printed in capitals after a drop cap.
#: A one-letter word ("O COME", "I WILL") belongs to it.
OPENING_RE = re.compile(r"(?:\b[AIO]\s+)?\b[A-Z][A-Z'’]+\b")


class PsalterError(RuntimeError):
    """Raised when the psalter cannot be read whole."""


@dataclass(frozen=True)
class Section:
    """A division of Psalm 119: eight verses under a Latin incipit."""

    number: str
    latin: str
    first: int
    last: int


@dataclass(frozen=True)
class Psalm:
    number: int
    latin: str
    #: Verse texts, verse 1 first, without numbers.
    texts: list[str]
    sections: list[Section] = field(default_factory=list)

    @property
    def verses(self) -> list[str]:
        """The bundle form: verse 1 un-numbered, later verses prefixed 'N '."""
        return [t if i == 0 else f"{i + 1} {t}" for i, t in enumerate(self.texts)]


def _flatten(raw: str) -> str:
    text = NOTES_COLUMN_RE.sub("", raw)
    text = SUP_RE.sub("", text)
    # Small capitals (L<font size="-1">ORD</font>) and drop caps join without a
    # space, so tags vanish outright; only block boundaries become spaces.
    text = BREAK_RE.sub(" ", text)
    text = TAG_RE.sub("", text)
    text = html_module.unescape(text).replace("\xa0", " ")
    text = re.sub(r"\s+", " ", text)
    text = FOOTER_RE.sub("", text)
    for pattern in FURNITURE_RES:
        text = pattern.sub("", text)
    return text.strip()


def _clean(fragment: str) -> str:
    # The pause always stands between spaces: justus prints "up* the light"
    # in 4:7 and "praised;* he is" in 96:4.
    fragment = re.sub(r"\s*\*\s*", " * ", fragment)
    return re.sub(r"\s+", " ", fragment).strip()


def _split_opening(body: str, where: str) -> tuple[str, str]:
    """Split '<Latin incipit> <OPENING words...>' at the capitalised word."""
    match = OPENING_RE.search(body)
    if match is None:
        raise PsalterError(f"{where}: no capitalised opening word in {body[:80]!r}")
    return _clean(body[: match.start()]).rstrip("."), body[match.start() :]


def _numbered(body: str, first: int, where: str) -> list[str]:
    """Split a run whose first verse is ``first`` (unnumbered) at each later
    verse number, found strictly in sequence."""
    texts: list[str] = []
    position = 0
    start = 0
    number = first + 1
    while True:
        marker = re.compile(rf"(?:(?<=\s)|(?<=[;:,.!?]))({number}) (?=[A-Z(‘'])")
        match = marker.search(body, position)
        if match is None:
            break
        texts.append(_clean(body[start : match.start()]))
        start = match.end()
        position = match.end()
        number += 1
    texts.append(_clean(body[start:]))
    if any(not t for t in texts):
        raise PsalterError(f"{where}: an empty verse in {body[:80]!r}")
    return texts


def _psalm_119(body: str) -> tuple[str, list[str], list[Section]]:
    texts: list[str] = []
    sections: list[Section] = []
    position = 0
    starts: list[int] = []
    for roman in ROMAN:
        match = re.compile(rf"(?:^|\s){roman}\.\s").search(body, position)
        if match is None:
            raise PsalterError(f"Psalm 119: section {roman} not found")
        starts.append(match.start())
        position = match.end()
    starts.append(len(body))
    for index, roman in enumerate(ROMAN):
        chunk = body[starts[index] : starts[index + 1]].strip()
        chunk = chunk[len(roman) + 1 :]
        latin, rest = _split_opening(chunk, f"Psalm 119 {roman}")
        first = index * 8 + 1
        verses = _numbered(rest, first, f"Psalm 119 {roman}")
        if len(verses) != 8:
            raise PsalterError(f"Psalm 119 {roman}: {len(verses)} verses, expected 8")
        texts.extend(verses)
        sections.append(Section(roman, latin, first, first + 7))
    return sections[0].latin, texts, sections


def _page_text(path: Path) -> str:
    """One page's text from its first psalm heading on: the page header (site
    navigation, 'The Psalter or Psalms of David') would otherwise join the last
    verse of the page before."""
    text = _flatten(path.read_text(encoding="latin-1"))
    first = HEADING_RE.search(text)
    if first is None:
        raise PsalterError(f"{path.name}: no psalm heading")
    return text[first.start() :]


def _apply_errata(psalms: dict[int, Psalm]) -> None:
    for (number, verse), (found, corrected) in ERRATA.items():
        texts = psalms[number].texts
        if texts[verse - 1].count(found) != 1:
            raise PsalterError(
                f"erratum for Psalm {number}:{verse} no longer applies: "
                f"{found!r} not found once in {texts[verse - 1]!r}"
            )
        texts[verse - 1] = texts[verse - 1].replace(found, corrected)


def parse_1928(paths: list[Path], errata: bool = True) -> dict[int, Psalm]:
    """Read the three justus.anglican.org pages into 150 psalms."""
    text = " ".join(_page_text(p) for p in paths)
    headings = list(HEADING_RE.finditer(text))
    psalms: dict[int, Psalm] = {}
    for index, heading in enumerate(headings):
        number = int(heading.group(1))
        end = headings[index + 1].start() if index + 1 < len(headings) else len(text)
        body = text[heading.end() : end]
        if number == 119:
            latin, texts, sections = _psalm_119(body)
            psalms[number] = Psalm(number, latin, texts, sections)
            continue
        latin, rest = _split_opening(body, f"Psalm {number}")
        psalms[number] = Psalm(number, latin, _numbered(rest, 1, f"Psalm {number}"))

    missing = sorted(set(range(1, 151)) - set(psalms))
    if missing or len(headings) != 150:
        raise PsalterError(
            f"read {len(headings)} psalm headings; missing {missing[:20]}"
        )
    if errata:
        _apply_errata(psalms)
    return psalms


def verse_counts_1662(paths: list[Path]) -> dict[int, int]:
    """Highest verse number of each psalm in the 1662 transcription.

    Read only to cross-check the 1928 numbering against an independent source.
    """
    counts: dict[int, int] = {}
    raw = " ".join(p.read_text(encoding="latin-1") for p in paths)
    parts = re.split(r'<a name="(\d+)">Psalm \d+\s*</a>', raw)
    for index in range(1, len(parts), 2):
        number = int(parts[index])
        body = parts[index + 1]
        found = [int(n) for n in re.findall(r"(?:^|<br>|\n)\s*(\d{1,3})\.\s", body)]
        counts[number] = max(found, default=1)
    return counts


def load(sources_dir: Path) -> dict[int, Psalm]:
    return parse_1928([sources_dir / f"psalter/1928/Psalms{n}.htm" for n in (1, 2, 3)])


def parse_covert(paths: list[Path]) -> dict[int, list[str]]:
    """Verse texts from prayer.covert.org's own 1928 psalter (Psalter/Bk1-5).

    Read only by the tests: a second, independent transcription of the same
    edition, so a defect in one copy shows up as a disagreement with the other.
    Psalm 119's sections are concatenated in order.
    """
    psalms: dict[int, list[str]] = {}
    for path in paths:
        raw = path.read_text(encoding="latin-1")
        raw = raw[: raw.find('<p><a href="Bk')] if '<p><a href="Bk' in raw else raw
        raw = re.sub(
            r'<a name="Day\d+[ME]"></a>\s*<P>\s*<CENTER>.*?</CENTER>', " ", raw, flags=re.S | re.I
        )
        parts = re.split(r'<a name="Ps(\d+)"></a>', raw)
        for index in range(1, len(parts), 2):
            psalms[int(parts[index])] = _covert_psalm(parts[index + 1])
    return psalms


def _covert_psalm(body: str) -> list[str]:
    # A section heading (Psalm 119) or the psalm heading marks where an
    # unnumbered first verse begins.
    body = re.sub(r"<center>.*?</center>", "\n\u00a7\n", body, flags=re.S | re.I)
    body = re.sub(r"(?i)<br\s*/?>", "\n", body)
    body = TAG_RE.sub("", body)
    body = html_module.unescape(body).replace("\xa0", " ")
    verses: list[str] = []
    fresh = False
    for line in body.split("\n"):
        line = _clean(line)
        if line == "\u00a7":
            fresh = True
            continue
        if not line:
            continue
        match = re.match(r"^(\d+)\s+(.*)$", line)
        if match and int(match.group(1)) == len(verses) + 1:
            verses.append(match.group(2))
        elif fresh or not verses:
            verses.append(line)
        else:
            verses[-1] = f"{verses[-1]} {line}"
        fresh = False
    return verses


def words(text: str) -> list[str]:
    """Lower-case words only: the comparison ignores case, punctuation, pointing."""
    text = text.lower().replace("\u2019", "").replace("'", "").replace("-", "")
    return re.findall(r"[a-z]+", text)
