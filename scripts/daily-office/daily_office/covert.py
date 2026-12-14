"""The fixed order of Morning and Evening Prayer, from prayer.covert.org.

prayer.covert.org is the approved web implementation of *Divine Worship: Daily
Office* (North American edition). Its index.html carries every fixed text in a
hidden ``<span id=...>`` that its scripts copy into the office; this module
reads those spans from the cached snapshot (sources/covert/index.html) and
turns each into an ``ordinary`` entry of the bundle.

Nothing here is retyped: every line comes out of the snapshot. Where covert
offers a choice the default it shows is taken, and the choice is noted on the
entry's source below (the full Psalm 95 Venite; the lay form of the Lesser
Litany is the first column, the clergy form the second).

The texts are then checked against the 1928 and 1662 Prayer Books in
tests/test_ordinary.py, with every intended difference allow-listed there.
"""

from __future__ import annotations

import html as htmllib
import re
from dataclasses import dataclass, field
from pathlib import Path

SPAN_OPEN_RE = re.compile(r"<span\b[^>]*>", re.I)
SPAN_ANY_RE = re.compile(r"<(/?)span\b[^>]*>", re.I)
COMMENT_RE = re.compile(r"<!--.*?-->", re.S)
SMALL_CAPS_RE = re.compile(
    r'<span style="font-variant:small-caps;">(.*?)</span>', re.I | re.S
)
NOTPRINTED_RE = re.compile(
    r"<(span|a) class=notprinted[^>]*>.*?</\1>", re.I | re.S
)
TAG_RE = re.compile(r"<[^>]+>")
BR_RE = re.compile(r"<br\s*/?>", re.I)
SPACE_RE = re.compile(r"[ \t\r\n\xa0]+")


class CovertError(ValueError):
    """Raised when the snapshot no longer has the shape this module reads."""


@dataclass
class Line:
    speaker: str
    text: str
    #: Daily Office addition: the line is part of the Gloria Patri, which DW:DO
    #: omits in Passiontide (see rules.gloria_patri).
    gloria: bool = False

    def as_json(self) -> dict[str, object]:
        out: dict[str, object] = {"speaker": self.speaker, "text": self.text}
        if self.gloria:
            out["gloria"] = True
        return out


@dataclass
class Ordinary:
    title: str = ""
    subtitle: str = ""
    rubric: str = ""
    lines: list[Line] = field(default_factory=list)
    #: The span(s) of covert's index.html the text was read from.
    source: str = ""

    @property
    def pointed(self) -> bool:
        return any(" * " in f" {line.text} " for line in self.lines)

    def as_json(self) -> dict[str, object]:
        return {
            "title": self.title,
            "subtitle": self.subtitle,
            "rubric": self.rubric,
            "lines": [line.as_json() for line in self.lines],
            "pointed": self.pointed,
        }


# --- HTML helpers --------------------------------------------------------------


def span(document: str, span_id: str) -> str:
    """The inner HTML of ``<span id="span_id">``, nested spans balanced."""
    match = re.search(
        rf'<span id=(?:"{re.escape(span_id)}"|{re.escape(span_id)}\b)[^>]*>', document
    )
    if match is None:
        raise CovertError(f"no <span id={span_id!r}> in the covert snapshot")
    depth, position = 1, match.end()
    for tag in SPAN_ANY_RE.finditer(document, position):
        depth += -1 if tag.group(1) else 1
        if depth == 0:
            return document[match.end() : tag.start()]
    raise CovertError(f"<span id={span_id!r}> is never closed")


def _prepare(fragment: str) -> str:
    fragment = COMMENT_RE.sub(
        lambda m: "\x00GLORIA\x00"
        if "BeginGloria" in m.group(0)
        else ("\x00/GLORIA\x00" if "EndGloria" in m.group(0) else ""),
        fragment,
    )
    fragment = re.sub(r"<script\b.*?</script>", "", fragment, flags=re.S | re.I)
    fragment = SMALL_CAPS_RE.sub(lambda m: m.group(1).upper(), fragment)
    fragment = NOTPRINTED_RE.sub("", fragment)
    return fragment


def text(fragment: str) -> str:
    """Plain text of an HTML fragment on one line."""
    fragment = BR_RE.sub(" ", fragment)
    plain = htmllib.unescape(TAG_RE.sub("", fragment)).replace("\x00GLORIA\x00", "")
    plain = plain.replace("\x00/GLORIA\x00", "").replace("—", " — ")
    plain = SPACE_RE.sub(" ", plain).strip()
    # covert writes the dash as "Light&mdash;of"; keep it as the BCP prints it.
    return plain.replace(" — ", "—")


def _is_gloria(line: str) -> bool:
    return line.startswith(("Glory be to the Father", "As it was in the beginning"))


def _heading(fragment: str) -> tuple[str, str, str, str]:
    """title, subtitle, rubric and the fragment without its heading.

    covert heads a canticle with ``<p align=center><i>Title.<br><small>
    Source</small></i><br><span class=rubric>...</span></p>``.
    """
    match = re.search(r"<p align=center>(.*?)</p>", fragment, re.S | re.I)
    if match is None:
        return "", "", "", fragment
    head = match.group(1)
    rubric = ""
    rubric_match = re.search(r"<span class=rubric>(.*?)</span>", head, re.S | re.I)
    if rubric_match:
        rubric = text(rubric_match.group(1)).strip("()")
        head = head[: rubric_match.start()] + head[rubric_match.end() :]
    subtitle = ""
    small = re.search(r"<small>(.*?)</small>", head, re.S | re.I)
    if small:
        subtitle = text(small.group(1))
        head = head[: small.start()] + head[small.end() :]
    title = text(head)
    # "Magnificat. St. Luke i. 46." and "Jubilate Deo. Psalm c." carry their
    # source in the title where the Benedictus has it in <small>; the Venite
    # has it as a rubric "(Psalm xcv.)". All three become the subtitle.
    split = re.match(r"^(.*?\.) ((?:St\. Luke|Psalm) .*)$", title)
    if split and not subtitle:
        title, subtitle = split.group(1), split.group(2)
    if re.match(r"^Psalm [ivxlc]+\.$", rubric) and not subtitle:
        subtitle, rubric = rubric, ""
    rest = fragment[: match.start()] + fragment[match.end() :]
    return title, subtitle, rubric, rest


def _canticle_lines(fragment: str) -> list[Line]:
    """Each ``<p class=canticle>`` is one line. A paragraph without a pause
    whose parts are broken with ``<br>`` (the Te Deum) gives one line per part;
    a pointed one keeps its break as a space (the Benedicite's "*<br>")."""
    lines: list[Line] = []
    in_gloria = False
    for match in re.finditer(
        r"(\x00/?GLORIA\x00)|<p class=canticle>(.*?)(?=<p\b|</p>|\x00|$)",
        fragment,
        re.S | re.I,
    ):
        if match.group(1):
            in_gloria = match.group(1) == "\x00GLORIA\x00"
            continue
        body = match.group(2)
        body = re.sub(r"<i><small>\(No Gloria Patri.*?</small></i>", "", body, flags=re.S)
        body = re.sub(r"<br>\s*&nbsp;\s*$", "", body.strip(), flags=re.I)
        parts = [body] if "*" in body else BR_RE.split(body)
        for part in parts:
            value = text(part)
            if value:
                lines.append(Line("", value, gloria=in_gloria or _is_gloria(value)))
    return lines


def _paragraphs(fragment: str) -> list[str]:
    return [
        value
        for value in (text(p) for p in re.split(r"</?p\b[^>]*>", fragment, flags=re.I))
        if value
    ]


SPEAKERS = {
    "Officiant": "Officiant",
    "Lay Officiant": "Officiant",
    "Priest or Deacon": "Officiant",
    "People": "People",
    "Officiant and people": "All",
    "Officiant and People": "All",
    "V": "Officiant",
    "V.": "Officiant",
    "R": "People",
    "R.": "People",
}


def _table_lines(fragment: str, column: int = 0) -> list[Line]:
    """Rows of a covert table of versicles: a label cell, then the text.

    ``column`` picks one of two side-by-side forms (the Lesser Litany's lay and
    clergy columns)."""
    lines: list[Line] = []
    pending_all = False
    in_gloria = False
    for row in re.split(r"<tr\b[^>]*>", fragment, flags=re.I)[1:]:
        if "\x00GLORIA\x00" in row:
            in_gloria = True
        cells = [text(c) for c in re.split(r"<td\b[^>]*>", row, flags=re.I)[1:]]
        cells = [c for c in cells if c not in ("", "\xa0")]
        if "\x00/GLORIA\x00" in row:
            in_gloria = False
        if not cells:
            continue
        label = cells[0].rstrip(":").strip()
        if label in SPEAKERS and len(cells) == 1 and "and" in label:
            pending_all = True
            continue
        if label in SPEAKERS and len(cells) >= 2:
            pairs = [(cells[i], cells[i + 1]) for i in range(0, len(cells) - 1, 2)]
            # keep label/text pairs only; drop a stray rubric box
            pairs = [(a.rstrip(":").strip(), b) for a, b in pairs if a.rstrip(":").strip() in SPEAKERS]
            if column < len(pairs):
                who, said = pairs[column]
                lines.append(Line(SPEAKERS[who], said, gloria=in_gloria))
            continue
        if pending_all:
            lines.append(Line("All", cells[0], gloria=in_gloria or _is_gloria(cells[0])))
            continue
    return lines


def _versicles(fragment: str) -> list[Line]:
    """``V: ...<br>R: ...`` paragraphs, then "Let us pray." and a collect."""
    lines: list[Line] = []
    for paragraph in re.split(r"</?p\b[^>]*>", fragment, flags=re.I):
        for part in BR_RE.split(paragraph):
            value = text(part)
            if not value:
                continue
            match = re.match(r"^([VR])[:.]\s*(.*)$", value)
            if match:
                lines.append(Line(SPEAKERS[match.group(1)], match.group(2)))
            else:
                lines.append(Line("Officiant", value))
    return lines


# --- the entries ---------------------------------------------------------------


def _canticle(document: str, span_id: str) -> Ordinary:
    fragment = _prepare(span(document, span_id))
    title, subtitle, rubric, rest = _heading(fragment)
    return Ordinary(title, subtitle, rubric, _canticle_lines(rest), source=span_id)


def _collect(document: str, span_id: str) -> Ordinary:
    fragment = _prepare(span(document, span_id))
    head = re.search(r"<center>(.*?)</center>", fragment, re.S | re.I)
    if head is None:
        raise CovertError(f"{span_id}: no centred title")
    title = text(head.group(1))
    body = fragment[head.end() :]
    return Ordinary(title, "", "", [Line("Officiant", p) for p in _paragraphs(body)], source=span_id)


def _marian(document: str, span_id: str, prayer_id: str | None = None) -> Ordinary:
    fragment = _prepare(span(document, span_id))
    rubric_match = re.search(r"<p class=rubric>(.*?)</p>", fragment, re.S | re.I)
    rubric = text(rubric_match.group(1)).lstrip("¶ ").strip() if rubric_match else ""
    if rubric_match:
        fragment = fragment[rubric_match.end() :]
    title_match = re.search(r"<i>([^<]*?)</i>", fragment, re.S)
    if title_match is None:
        raise CovertError(f"{span_id}: no title")
    title = text(title_match.group(1))
    fragment = fragment[title_match.end() :]
    # The hymn runs until the versicle (or the end, for Alma Redemptoris).
    split = re.search(r"<font color=red>V:|<p>\s*V\.", fragment)
    hymn_html = fragment[: split.start()] if split else fragment
    rest = fragment[split.start() :] if split else ""
    lines = [
        Line("All", value)
        for value in (text(part) for part in BR_RE.split(hymn_html))
        if value
    ]
    if prayer_id is not None:
        prayer = _prepare(span(document, prayer_id))
        prayer = re.sub(r"<p class=rubric>.*?</p>", "", prayer, flags=re.S | re.I)
        rest = prayer
    lines.extend(_versicles(rest))
    source = span_id + (f" + {prayer_id}" if prayer_id else "")
    return Ordinary(title, "", rubric, lines, source=source)


UNCLOSED_RUBRIC_RE = re.compile(
    r"(<span class=rubric>)((?:(?!</span>|</p>).)*)(</p>)", re.S | re.I
)


def extract(document: str) -> dict[str, Ordinary]:
    """Every ordinary id of the bundle, read out of covert's index.html."""
    out: dict[str, Ordinary] = {}
    # covert leaves the rubric span after the Evening Responsory unclosed; a
    # browser closes it at the paragraph's end, and so does this.
    document = UNCLOSED_RUBRIC_RE.sub(r"\1\2</span>\3", document)

    # The Penitential Rite: bidding, confession and absolution in one span.
    rite = _prepare(span(document, "PenitentialRite"))
    bidding_rubric = re.search(r"<p>&para; <i>(Then the officiant.*?)</i></p>", rite, re.S)
    bidding = re.search(r"(LET us humbly confess.*?)<span id=\"ExhortationPop\"", rite, re.S)
    confession = re.search(
        r"<p>&para; <i>(To be said by the whole Congregation.*?)</i></p><p>(.*?)</p>", rite, re.S
    )
    absolution = re.search(
        r"<span class=rubric>&para; (If a Priest or Deacon officiates.*?)</span><br>(.*?)</p>",
        rite,
        re.S,
    )
    if not (bidding_rubric and bidding and confession and absolution):
        raise CovertError("PenitentialRite no longer has bidding, confession and absolution")
    out["confession-bidding"] = Ordinary(
        "",
        "",
        text(bidding_rubric.group(1)),
        [Line("Officiant", text(bidding.group(1)))],
        source="PenitentialRite",
    )
    out["general-confession"] = Ordinary(
        "A General Confession.",
        "",
        text(confession.group(1)),
        [Line("All", text(confession.group(2)))],
        source="PenitentialRite",
    )
    out["absolution"] = Ordinary(
        "",
        "",
        text(absolution.group(1)),
        [Line("Officiant", text(absolution.group(2)))],
        source="PenitentialRite",
    )
    exhortation = _prepare(span(document, "Exhortation"))
    out["exhortation"] = Ordinary(
        "", "", "Or this exhortation, especially during Lent.",
        [Line("Officiant", p) for p in _paragraphs(exhortation)], source="Exhortation",
    )  # fmt: skip

    # The responsories. covert shows "Praise ye the Lord" with "Alleluia" as an
    # alternative box; in Eastertide its checkAlleluia() replaces the pair with
    # "Officiant and People: Alleluia." alone.
    for office, span_id in (("mp", "Responsory"), ("ep", "ResponsoryE")):
        fragment = _prepare(span(document, span_id))
        title = text(re.search(r"<td colspan=5><i>(.*?)</i>", fragment).group(1))
        # The rubric after the table ("The Invitatory Psalm and Canticles are
        # recited by everyone in unison") is about what follows, not this.
        fragment = fragment.split("</table>", 1)[0]
        fragment = re.sub(
            r"<td> &nbsp; &nbsp; &nbsp; </td>\s*<td colspan=2 rowspan=2.*?</td></tr>",
            "</tr>",
            fragment,
            flags=re.S,
        )
        lines = _table_lines(fragment)
        out[f"{office}-responsory"] = Ordinary(title, "", "", lines, source=span_id)
        alleluia = [line for line in lines if line.text != "Praise ye the Lord."]
        alleluia = [line for line in alleluia if line.text != "The Lord's Name be praised."]
        alleluia.append(Line("All", "Alleluia."))
        out[f"{office}-responsory-alleluia"] = Ordinary(
            title, "", "", alleluia, source=f"{span_id} with checkAlleluia()"
        )

    # Invitatories and canticles.
    for key, span_id in (
        ("venite", "Venite"),
        ("jubilate", "JubilateDeo"),
        ("pascha-nostrum", "Paschanostrum"),
        ("invitatory-good-friday", "GoodFridayInvitatory"),
        ("invitatory-whitsuntide", "WhitsuntideInvitatory"),
        ("invitatory-christmas", "ChristmasInvitatory"),
        ("te-deum", "TeDeum"),
        ("benedictus-es", "Benedictus_es"),
        ("benedicite", "Benedicite"),
        ("salvator-mundi", "SalvatorMundi"),
        ("cantemus-domino", "CantemusDomino"),
        ("kyrie-pantokrator", "KyriePantokrator"),
        ("ecce-deus", "EcceDeus"),
        ("surge-illuminare", "SurgeIlluminare"),
        ("benedictus", "Benedictus"),
        ("magnificat", "Magnificat"),
        ("nunc-dimittis", "Nunc_dimittis"),
    ):
        out[key] = _canticle(document, span_id)

    # Phos hilaron: covert prints the prose version and a metrical one side by
    # side; the first column is the prose text of DW:DO.
    phos = _prepare(span(document, "PhosHilaron"))
    rubric = text(re.search(r"<span class=rubric>(.*?)</span>", phos, re.S).group(1))
    columns = re.split(r"<td>", phos)
    out["phos-hilaron"] = Ordinary(
        "Phos hilaron.",
        "",
        rubric.lstrip("¶ ").strip(),
        _canticle_lines(columns[1]),
        source="PhosHilaron (first column)",
    )

    creed = _prepare(span(document, "ApostlesCreed"))
    head = re.search(r"<center>(.*?)</center>", creed, re.S)
    out["apostles-creed"] = Ordinary(
        # covert misprints the title "The Apostle's Creed."; DW:DO, like the
        # 1928 BCP, has "The Apostles' Creed".
        text(head.group(1)).replace("Apostle's", "Apostles'"),
        "",
        "",
        [Line("All", p) for p in _paragraphs(creed[head.end() :])],
        source="ApostlesCreed",
    )

    pater = _prepare(span(document, "PaterNoster"))
    litany_html, prayer_html = pater.split("</table>", 1)
    kyrie = re.search(r"<td colspan=5 align=center>(.*?)</td>", litany_html, re.S)
    kyrie_lines = []
    for part in BR_RE.split(kyrie.group(1)):
        value = text(part)
        if value:
            kyrie_lines.append(Line("People" if "<b>" in part else "Officiant", value))
    litany_rows = litany_html[: kyrie.start()]
    rubrics = re.findall(r"<span class=rubric>(.*?)</span>", litany_rows, re.S)
    lay, clergy = _table_lines(litany_rows, 0), _table_lines(litany_rows, 1)
    out["lesser-litany"] = Ordinary(
        "The Lesser Litany.",
        "",
        text(rubrics[0]).lstrip("¶ ").strip(),
        lay + kyrie_lines,
        source="PaterNoster (lay column)",
    )
    out["lesser-litany-clergy"] = Ordinary(
        "The Lesser Litany.",
        "",
        text(rubrics[1]).lstrip("¶ ").strip(),
        clergy + kyrie_lines,
        source="PaterNoster (clergy column)",
    )
    head = re.search(r"<center><i>(.*?)</i></center>", prayer_html, re.S)
    out["lords-prayer"] = Ordinary(
        text(head.group(1)),
        "",
        "",
        [Line("All", text(prayer_html[head.end() :]))],
        source="PaterNoster",
    )

    suffrages = _prepare(span(document, "SuffragesA"))
    lines = _table_lines(suffrages)
    for office in ("mp", "ep"):
        out[f"{office}-suffrages"] = Ordinary(
            "The Suffrages.", "", "", [Line(l.speaker, l.text) for l in lines], source="SuffragesA"
        )

    for key, span_id in (
        ("collect-peace-mp", "CollectForPeaceMorning"),
        ("collect-grace", "CollectForGrace"),
        ("collect-peace-ep", "CollectForPeaceEvening"),
        ("collect-aid", "CollectForAid"),
    ):
        out[key] = _collect(document, span_id)

    # The Closing: the Prayer of St Chrysostom, "Let us bless the Lord", and
    # the Grace. covert adds " Alleluia. Alleluia." to both halves of the
    # versicle in the Easter Octave and on Whitsunday (ClosingAlleluia).
    closing = _prepare(span(document, "Closing"))
    parts = re.split(r"<p>", closing)
    chrysostom = parts[1]
    versicle = parts[2]
    grace = parts[3]
    head = re.search(r"<center>(.*?)</center>", chrysostom, re.S)
    out["chrysostom"] = Ordinary(
        text(head.group(1)), "", "",
        [Line("Officiant", text(chrysostom[head.end():]))], source="Closing",
    )  # fmt: skip
    v_r = _versicles(versicle)
    head = re.search(r"<center>(.*?)</center>", grace, re.S | re.I)
    grace_title = text(re.sub(r"<small>.*?</small>", "", head.group(1), flags=re.S | re.I))
    grace_subtitle = text(re.search(r"<small>(.*?)</small>", head.group(1), re.S | re.I).group(1))
    grace_line = Line("Officiant", text(grace[head.end() :]))
    out["grace"] = Ordinary(grace_title, grace_subtitle, "", v_r + [grace_line], source="Closing")
    out["grace-alleluia"] = Ordinary(
        grace_title,
        grace_subtitle,
        "",
        [Line(l.speaker, f"{l.text} Alleluia. Alleluia.") for l in v_r] + [grace_line],
        source="Closing with ClosingAlleluia",
    )

    out["alma-redemptoris"] = _marian(document, "AlmaRedemptorisMaterHymn", "AngelusPrayer")
    out["alma-redemptoris-christmas"] = _marian(
        document, "AlmaRedemptorisMaterHymn", "InviolatePrayer"
    )
    out["ave-regina"] = _marian(document, "AveReginaCoelorum")
    out["regina-coeli"] = _marian(document, "ReginaCoeli")
    out["salve-regina"] = _marian(document, "SalveRegina")
    return out


def load(sources_dir: Path) -> dict[str, Ordinary]:
    document = (sources_dir / "covert" / "index.html").read_text(encoding="utf-8", errors="strict")
    return extract(document)


# --- lesson announcements ------------------------------------------------------

END_LESSON_RE = re.compile(r'EndLesson="<p>(.*?)</p>"')
ANNOUNCE_RE = re.compile(r"splitstr\[l\]='(A Lesson from the )'\+announce\+' '\+bookinfo\+'\.'")
ABBREVIATIONS_RE = re.compile(r"BibleBookAbbreviations = \{(.*?)\n\}", re.S)
ENTRY_RE = re.compile(r"'(\w+)':\['([^']*)','([^']*)'\]")

#: The bundle's canonical book names (daily_office.citation) that covert's
#: table spells differently. Everything else matches covert's name once a
#: leading "1 "/"2 "/"3 " is set aside.
COVERT_NAME = {
    "Sirach": "Ecclesiasticus",
    "Song of Solomon": "Song of Songs",
    "The Acts of the Apostles": "Acts of the Apostles",
    "Wisdom of Solomon": "Wisdom",
}


def lesson_texts(scripts: str) -> tuple[str, str]:
    """The lesson's closing sentence and the announcement's opening words,
    from prayerscripts.js (``EndLesson`` and ``Lesson()``)."""
    end = END_LESSON_RE.search(scripts)
    announce = ANNOUNCE_RE.search(scripts)
    if end is None or announce is None:
        raise CovertError("prayerscripts.js no longer has EndLesson or Lesson()")
    return end.group(1), announce.group(1)


def book_announcements(scripts: str) -> dict[str, tuple[str, str]]:
    """covert abbreviation -> (book name, announcement prefix)."""
    table = ABBREVIATIONS_RE.search(scripts)
    if table is None:
        raise CovertError("prayerscripts.js no longer has BibleBookAbbreviations")
    return {key: (name, prefix) for key, name, prefix in ENTRY_RE.findall(table.group(1))}


def announce_book(book: str, table: dict[str, tuple[str, str]]) -> str:
    """The words covert puts after "A Lesson from the " for a book, as its
    ``Lesson()`` builds them: "Book of the Prophet Isaiah", "First Letter of
    Saint Paul to the Corinthians", "Second Letter of John"."""
    number, base = "", book
    match = re.match(r"^([1-3]) (.+)$", book)
    if match:
        number, base = match.group(1), match.group(2)
    base = COVERT_NAME.get(base, base)
    for name, prefix in table.values():
        if name == base:
            break
    else:
        raise CovertError(f"covert's table has no announcement for {book!r}")
    if number:
        if name == "John":
            prefix = "* Letter of"
        if prefix.startswith("*"):
            prefix = {"1": "First", "2": "Second", "3": "Third"}[number] + prefix[1:]
    return f"{prefix} {name}".strip()
