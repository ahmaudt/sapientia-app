"""Build Sapientia/Resources/Liturgy/daily-office.json from the cached sources.

    DAILY_OFFICE_BIBLE_EPUB=/path/to/the.epub uv run python -m daily_office.build

Deterministic: the same cached sources and ePub give byte-identical output.
Every day in coverage is either complete or listed in anomalies.json, and any
anomaly makes the build exit 1 without writing the bundle.
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import re
import sys
import tempfile
import zipfile
from dataclasses import dataclass, field
from pathlib import Path

from daily_office import bible, citation, covert, extract, office, ordo, psalter, rules
from daily_office.sources import SOURCES_DIR, load_manifest, verify

PIPELINE_DIR = Path(__file__).resolve().parent.parent
REPO_ROOT = PIPELINE_DIR.parent.parent
OUTPUT = REPO_ROOT / "Sapientia" / "Resources" / "Liturgy" / "daily-office.json"
ANOMALIES = PIPELINE_DIR / "anomalies.json"
REPORT = PIPELINE_DIR / "build-report.json"
EPUB_ENV = "DAILY_OFFICE_BIBLE_EPUB"

#: The Ordo every date in the bundle is read from. Its year runs from the First
#: Sunday of Advent 2026 to 31 December 2027.
ORDO = "ordo/2027/ordo.html"
FIRST = dt.date(2026, 11, 29)

#: Cached sources the bundle is built from (the rest are read only by tests).
BUILD_SOURCES = (ORDO, "covert/index.html", "covert/include/prayerscripts.js") + tuple(
    f"psalter/1928/Psalms{n}.htm" for n in (1, 2, 3)
)

DISPLAY_BOOK = {"The Acts of the Apostles": "Acts"}

REQUIRED_ORDINARY = (
    "confession-bidding general-confession absolution mp-responsory ep-responsory "
    "venite jubilate pascha-nostrum te-deum benedictus-es benedicite benedictus "
    "magnificat nunc-dimittis apostles-creed lesser-litany lords-prayer mp-suffrages "
    "ep-suffrages collect-peace-mp collect-grace collect-peace-ep collect-aid grace "
    "alma-redemptoris ave-regina regina-coeli salve-regina"
).split()


@dataclass
class Result:
    bundle: dict[str, object]
    anomalies: list[dict[str, str]] = field(default_factory=list)
    report: dict[str, object] = field(default_factory=dict)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def unpack_epub(epub: Path, into: Path) -> Path:
    """Unzip the ePub, refusing any member that would land outside ``into``."""
    with zipfile.ZipFile(epub) as archive:
        for member in archive.namelist():
            target = (into / member).resolve()
            if not target.is_relative_to(into.resolve()):
                raise bible.BibleError(f"ePub member escapes the folder: {member!r}")
        archive.extractall(into)
    return into


# --- passages --------------------------------------------------------------------


def _display(ref: citation.Ref, reading: extract.Reading) -> str:
    """ "Isaiah 3:1–15", with "-end" and whole chapters shown as the verses read."""
    book = DISPLAY_BOOK.get(ref.book, ref.book)
    if ref.book in citation.SINGLE_CHAPTER_BOOKS and all(
        line.chapter == 1 for line in reading.lines
    ):
        whole = [r for r in ref.ranges if r.start_verse is None]
        if whole:
            return book
    parts: list[str] = []
    previous_chapter: int | None = None
    for span in ref.ranges:
        verses = [
            line
            for line in reading.lines
            if span.start_chapter <= line.chapter <= (span.end_chapter or span.start_chapter)
        ]
        if span.start_verse is None:
            first, last = span.start_chapter, span.end_chapter or span.start_chapter
            parts.append(f"{first}" if first == last else f"{first}–{last}")
            previous_chapter = last
            continue
        start = (span.start_chapter, span.start_verse)
        end_chapter = span.end_chapter or span.start_chapter
        end_verse = span.end_verse if span.end_verse != citation.END else None
        if end_verse is None:
            end_verse = max(line.verse for line in verses if line.chapter == end_chapter)
        if start[0] == end_chapter:
            verse_part = f"{start[1]}" if start[1] == end_verse else f"{start[1]}–{end_verse}"
            if previous_chapter == start[0]:
                parts.append(verse_part)
            else:
                parts.append(f"{start[0]}:{verse_part}")
        else:
            parts.append(f"{start[0]}:{start[1]}–{end_chapter}:{end_verse}")
        previous_chapter = end_chapter
    text = parts[0]
    for part in parts[1:]:
        text += (", " if ":" not in part else "; ") + part
    return f"{book} {text}"


def _paragraphs(reading: extract.Reading) -> list[str]:
    """The RSV-2CE's paragraphs, every verse number inline as "N "."""
    paragraphs: list[list[str]] = []
    previous: extract.Line | None = None
    for line in reading.lines:
        new_chapter = previous is not None and line.chapter != previous.chapter
        gap = (
            previous is not None
            and not new_chapter
            and line.verse != (previous.through or previous.verse) + 1
            and (reading.book, line.chapter, line.verse - 1) not in extract.RSV_OMITTED
        )
        if previous is None or line.starts_paragraph or new_chapter or gap:
            paragraphs.append([])
        number = f"{line.verse}–{line.through}" if line.through else f"{line.verse}"
        paragraphs[-1].append(f"{number} {line.text}")
        previous = line
    return [" ".join(p) for p in paragraphs]


def parse_lesson(key: str, date: dt.date) -> citation.Ref:
    """The reference an Ordo lesson cell names (its first option, if "or")."""
    ref = citation.song_of_the_three(key) or citation.parse_citation(key, date)
    if not isinstance(ref, citation.Ref):
        raise citation.CitationError(f"{date}: {key!r} is not a Bible reference")
    return ref


def build_passage(
    index: bible.BibleIndex, key: str, date: dt.date, table: dict[str, tuple[str, str]]
) -> dict[str, object]:
    """A bundle passage for one Ordo citation."""
    ref = parse_lesson(key, date)
    reading = extract.extract(index, ref)
    if ref.book == citation.SONG_OF_THREE_BOOK:
        # Daniel 3 in the RSV-2CE's numbering of its Greek insertion.
        span = ref.ranges[0]
        display = f"Daniel 3:{span.start_verse}–{span.end_verse} (Song of the Three Children)"
        book = covert.announce_book("Daniel", table)
    else:
        display = _display(ref, reading)
        book = covert.announce_book(ref.book, table)
    return {"display": display, "book": book, "paragraphs": _paragraphs(reading)}


# --- days ------------------------------------------------------------------------------

REGION_RANK_RE = re.compile(r"\s*\(USA:\s*([^,()]*?)\s*,\s*Can:\s*([^()]*?)\s*\)")
RANK_WORD_RE = re.compile(r"\s+(Solemnity|Feast|Memorial|HDO)\b(?!day)")


def day_heading(day: ordo.Day) -> tuple[str, str]:
    """The day's title and rank for the USA, from the Ordo's own heading cell.

    St. Bede's ``Day.title`` drops rank words wherever they fall, which turns
    "Patronal Feastday of the USA" into "Patronal day" and leaves
    "(USA: , Can: )" behind; the heading is read afresh here. A split rank --
    "(USA: Memorial, Can: Feast)" -- keeps the USA's.
    """
    # The first row is the date's own ("1 Mon", "", heading, colour); on the
    # first of a month a banner row ("November 2027") comes before it.
    heads = [r for r in day.rows if len(r) > 2 and re.match(r"^\d{1,2} \w{3}$", r[0])]
    cell = heads[0][2] if heads else day.title
    ranks: list[str] = []
    split = REGION_RANK_RE.search(cell)
    if split:
        ranks.append(split.group(1))
        cell = cell[: split.start()] + cell[split.end() :]
    ranks.extend(RANK_WORD_RE.findall(cell))
    title = RANK_WORD_RE.sub("", cell)
    title = re.sub(r"^USA:\s*", "", title)
    return re.sub(r"\s+", " ", title).strip(), " ".join(ranks)


def _office_fields(
    cal: rules.Calendar, evening: bool
) -> dict[str, object]:
    season = (cal.evening_season or cal.season) if evening else cal.season
    alleluia = season in ("Eastertide", "Ascensiontide")
    prefix = "ep" if evening else "mp"
    return {
        "responsory": f"{prefix}-responsory-alleluia" if alleluia else f"{prefix}-responsory",
        "gloriaPatri": rules.gloria_patri(cal),
        "grace": "grace-alleluia" if rules.closing_alleluia(cal) else "grace",
    }


def build(sources_dir: Path, epub_dir: Path, epub_checksum: str) -> Result:
    anomalies: list[dict[str, str]] = []
    choices: list[dict[str, str]] = []
    te_deum: list[dict[str, str]] = []
    set_aside: list[dict[str, str]] = []

    psalms = psalter.load(sources_dir)
    counts = {number: len(p.texts) for number, p in psalms.items()}
    ordinary = covert.load(sources_dir)
    scripts = (sources_dir / "covert/include/prayerscripts.js").read_text(encoding="utf-8")
    end_lesson, announce = covert.lesson_texts(scripts)
    table = covert.book_announcements(scripts)
    ordinary["lesson-announce"] = covert.Ordinary(
        lines=[covert.Line("Officiant", f"{announce}{{book}}.")], source="Lesson()"
    )
    ordinary["lesson-ending"] = covert.Ordinary(
        lines=[covert.Line("Officiant", end_lesson)], source="EndLesson"
    )
    missing = [key for key in REQUIRED_ORDINARY if key not in ordinary]
    for key in missing:
        anomalies.append({"date": "", "where": f"ordinary {key}", "problem": "missing"})

    index = bible.build_index(epub_dir)
    days = [d for d in ordo.parse_ordo_file(sources_dir / ORDO) if d.date >= FIRST]
    last = days[-1].date
    expected = (last - FIRST).days + 1
    if len(days) != expected or len({d.date for d in days}) != expected:
        anomalies.append(
            {"date": "", "where": "ordo", "problem": f"{len(days)} days for {expected} dates"}
        )

    passages: dict[str, dict[str, object]] = {}
    out_days: dict[str, dict[str, object]] = {}
    for day in days:
        when = day.date.isoformat()
        try:
            found = office.day_office(day.rows)
            cal = rules.calendar(day.date)
            title, rank = day_heading(day)
            entry: dict[str, object] = {"title": title}
            for which, row in (("mp", found.mp), ("ep", found.ep)):
                cell = office.parse_psalms(row.psalms, counts)
                if cell.alternative:
                    choices.append(
                        {"date": when, "office": which, "took": cell.raw.split(" or ")[0],
                         "set_aside": cell.alternative}
                    )  # fmt: skip
                lessons = office.split_lessons(row.lessons)
                for key in lessons:
                    if key not in passages:
                        passages[key] = build_passage(index, key, day.date, table)
                    alternative = parse_lesson(key, day.date).alternative
                    if alternative:
                        choices.append(
                            {"date": when, "office": which, "took": key, "set_aside": alternative}
                        )
                part: dict[str, object] = {
                    "psalms": [ref.as_json() for ref in cell.refs],
                    "lessons": lessons,
                }
                if which == "mp":
                    ordo_te_deum = "Te Deum" in row.notes
                    if ordo_te_deum != rules.covert_te_deum(cal, rank, title):
                        te_deum.append(
                            {"date": when, "title": title, "ordo": ordo_te_deum,
                             "covert": not ordo_te_deum}
                        )  # fmt: skip
                    part["invitatory"] = rules.invitatory(cal, rank, title)
                    part["canticles"] = rules.mp_canticles(cal, ordo_te_deum)
                    part.update(_office_fields(cal, evening=False))
                else:
                    part["canticles"] = rules.ep_canticles(cal)
                    part["collectDate"] = rules.collect_date(
                        day.date, found.first_evensong
                    ).isoformat()
                    part["antiphon"] = rules.marian_antiphon(cal)
                    part["phosHilaron"] = rules.phos_hilaron(cal)
                    if found.first_evensong:
                        part["of"] = found.ep.of
                    part.update(_office_fields(cal, evening=True))
                entry[which] = part
            for row in found.set_aside:
                set_aside.append(
                    {"date": when, "office": f"{row.office} {row.kind}".strip(),
                     "why": "local (Cathedral)" if row.local else f"region {row.region}",
                     "psalms": row.psalms, "lessons": row.lessons}
                )  # fmt: skip
            out_days[when] = entry
        except (
            office.OfficeError,
            citation.CitationError,
            extract.ExtractError,
            bible.BibleError,
            covert.CovertError,
        ) as exc:
            anomalies.append({"date": when, "where": "day", "problem": str(exc)})

    for when, entry in out_days.items():
        for which in ("mp", "ep"):
            part = entry[which]
            ids = [part.get("invitatory"), *part["canticles"], part["responsory"], part["grace"]]
            if which == "ep" and part["antiphon"] is not None:
                ids.append(part["antiphon"])
            for key in ids:
                if key is not None and key not in ordinary:
                    anomalies.append(
                        {"date": when, "where": which, "problem": f"no ordinary {key!r}"}
                    )

    manifest = load_manifest()
    sources: dict[str, dict[str, str]] = {}
    for name in BUILD_SOURCES:
        meta = manifest[name]
        sources[name] = {
            "url": str(meta["url"]),
            "fetched_at": str(meta["fetched_at"]),
            "checksum": f"sha256:{meta['sha256']}",
        }
    sources["bible/rsv-2ce.epub"] = {
        "url": "Ignatius Press, The Ignatius Bible (RSV-2CE), ePub, ISBN 9781681495057",
        "fetched_at": "",
        "checksum": f"sha256:{epub_checksum}",
    }

    bundle: dict[str, object] = {
        "version": 1,
        "coverage": {"first": FIRST.isoformat(), "last": last.isoformat()},
        "region": office.REGION,
        "sources": sources,
        "ordinary": {key: ordinary[key].as_json() for key in sorted(ordinary)},
        "psalter": {
            str(n): {"latin": p.latin, "verses": p.verses} for n, p in sorted(psalms.items())
        },
        "passages": {key: passages[key] for key in sorted(passages)},
        "days": {key: out_days[key] for key in sorted(out_days)},
    }
    report = {
        "choices": choices,
        "te_deum_disagreements": te_deum,
        "set_aside_rows": set_aside,
        "ordinary_sources": {key: ordinary[key].source for key in sorted(ordinary)},
    }
    return Result(bundle, anomalies, report)


def _write_json(path: Path, value: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(value, ensure_ascii=False, indent=1, sort_keys=False) + "\n", encoding="utf-8"
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--bible", help=f"the RSV-2CE .epub (default: ${EPUB_ENV})")
    parser.add_argument("--output", type=Path, default=OUTPUT)
    args = parser.parse_args(argv)

    epub = args.bible or os.environ.get(EPUB_ENV)
    if not epub:
        print(f"Set {EPUB_ENV} to the Ignatius RSV-2CE .epub, or pass --bible.", file=sys.stderr)
        return 2
    epub_path = Path(epub)
    if not epub_path.is_file():
        print(f"{epub_path} is not a file.", file=sys.stderr)
        return 2
    verify()  # every cached source still matches its manifest checksum

    with tempfile.TemporaryDirectory(prefix="daily-office-epub-") as scratch:
        root = unpack_epub(epub_path, Path(scratch))
        result = build(SOURCES_DIR, root, _sha256(epub_path))

    _write_json(ANOMALIES, result.anomalies)
    _write_json(REPORT, result.report)
    if result.anomalies:
        for anomaly in result.anomalies:
            print(f"ANOMALY {anomaly['date']} {anomaly['where']}: {anomaly['problem']}")
        print(f"{len(result.anomalies)} anomalies; {args.output} not written.", file=sys.stderr)
        return 1

    payload = json.dumps(result.bundle, ensure_ascii=False, separators=(",", ":"))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(payload + "\n", encoding="utf-8")
    days = result.bundle["days"]
    print(
        f"wrote {args.output} ({len(payload.encode()) + 1:,} bytes): {len(days)} days, "
        f"{len(result.bundle['passages'])} passages, {len(result.bundle['ordinary'])} ordinary "
        f"texts; 0 anomalies"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
