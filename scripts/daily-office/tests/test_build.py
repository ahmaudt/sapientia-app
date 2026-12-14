"""The whole build: the bundle's contract, the anomaly gate, determinism, and
the days the brief names. Needs the ePub (DAILY_OFFICE_BIBLE_EPUB)."""

from __future__ import annotations

import datetime as dt
import json
import re

import pytest

from daily_office import build
from daily_office.build import REQUIRED_ORDINARY, Result

pytestmark = pytest.mark.integration


@pytest.fixture(scope="module")
def result(sources, epub, epub_dir):
    return build.build(sources, epub_dir, build._sha256(epub))


@pytest.fixture(scope="module")
def bundle(result):
    return result.bundle


def test_no_anomalies(result):
    assert result.anomalies == []


def test_contract_shape(bundle):
    assert bundle["version"] == 1
    assert bundle["coverage"] == {"first": "2026-11-29", "last": "2027-12-31"}
    for meta in bundle["sources"].values():
        assert set(meta) == {"url", "fetched_at", "checksum"}
        assert meta["checksum"].startswith("sha256:")
    assert set(REQUIRED_ORDINARY) <= set(bundle["ordinary"])
    for entry in bundle["ordinary"].values():
        assert set(entry) == {"title", "subtitle", "rubric", "lines", "pointed"}
        for line in entry["lines"]:
            assert line["speaker"] in {"Officiant", "People", "All", ""}
    assert sorted(bundle["psalter"], key=int) == [str(n) for n in range(1, 151)]
    for psalm in bundle["psalter"].values():
        assert set(psalm) == {"latin", "verses"}
    for key, passage in bundle["passages"].items():
        assert set(passage) == {"display", "book", "paragraphs"}, key
        assert passage["paragraphs"] and all(
            re.match(r"^\d+(–\d+)? \S", p) for p in passage["paragraphs"]
        ), key


def test_every_day_resolves(bundle):
    first = dt.date.fromisoformat(bundle["coverage"]["first"])
    last = dt.date.fromisoformat(bundle["coverage"]["last"])
    assert len(bundle["days"]) == (last - first).days + 1
    ordinary, passages, psalter = bundle["ordinary"], bundle["passages"], bundle["psalter"]
    for date, day in bundle["days"].items():
        assert day["title"], date
        for which in ("mp", "ep"):
            part = day[which]
            assert len(part["lessons"]) == 2 and all(l in passages for l in part["lessons"])
            for psalm in part["psalms"]:
                verses = psalter[str(psalm["psalm"])]["verses"]
                if "from" in psalm:
                    assert 1 <= psalm["from"] <= psalm["to"] <= len(verses), (date, psalm)
            ids = [*part["canticles"], part["responsory"], part["grace"]]
            ids += [part["invitatory"]] if which == "mp" else []
            ids += [part["antiphon"]] if which == "ep" and part["antiphon"] else []
            assert all(i in ordinary for i in ids), (date, ids)
        assert day["ep"]["collectDate"] in (date, (dt.date.fromisoformat(date) + dt.timedelta(1)).isoformat())


def test_gaudete_sunday(bundle):
    day = bundle["days"]["2026-12-13"]
    assert day["title"] == "THIRD SUNDAY OF ADVENT"
    assert [p["psalm"] for p in day["mp"]["psalms"]] == [63, 98]
    assert day["mp"]["lessons"] == ["Is 25:1-9", "Mt 25:1-30"]
    assert day["mp"]["canticles"] == ["te-deum", "benedictus"]
    assert day["ep"]["antiphon"] == "alma-redemptoris"
    assert bundle["passages"]["Is 25:1-9"]["paragraphs"][0].startswith("1 O LORD, you are my God")


def test_christmas_and_its_first_evensong(bundle):
    eve, day = bundle["days"]["2026-12-24"], bundle["days"]["2026-12-25"]
    assert eve["ep"]["collectDate"] == "2026-12-25"
    assert eve["ep"]["antiphon"] == "alma-redemptoris-christmas"
    assert day["mp"]["invitatory"] == "invitatory-christmas"
    assert bundle["passages"]["Lk 2:1-20"]["display"] == "Luke 2:1–20"


def test_end_and_book_forms(bundle):
    passage = bundle["passages"]["1 Jn 4:7-end"]
    assert passage["display"] == "1 John 4:7–21"
    assert passage["book"] == "First Letter of John"
    assert bundle["ordinary"]["lesson-announce"]["lines"][0]["text"] == "A Lesson from the {book}."


def test_deterministic(sources, epub, epub_dir, bundle):
    again = build.build(sources, epub_dir, build._sha256(epub)).bundle
    assert json.dumps(again, ensure_ascii=False) == json.dumps(bundle, ensure_ascii=False)


def test_anomalies_stop_the_build(monkeypatch, tmp_path, epub):
    monkeypatch.setattr(build, "ANOMALIES", tmp_path / "anomalies.json")
    monkeypatch.setattr(build, "REPORT", tmp_path / "report.json")
    monkeypatch.setattr(
        build, "build",
        lambda *a: Result({}, [{"date": "2027-01-01", "where": "day", "problem": "test"}]),
    )  # fmt: skip
    output = tmp_path / "daily-office.json"
    assert build.main(["--bible", str(epub), "--output", str(output)]) == 1
    assert not output.exists()
    assert json.loads((tmp_path / "anomalies.json").read_text())[0]["problem"] == "test"
