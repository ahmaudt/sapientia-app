"""Shared fixtures. Everything reads the cached sources under sources/; the
tests marked ``integration`` also need the RSV-2CE ePub and are skipped
without it."""

from __future__ import annotations

import os
import tempfile
from pathlib import Path

import pytest

from daily_office import bible, ordo
from daily_office.build import EPUB_ENV, unpack_epub

SOURCES = Path(__file__).resolve().parent.parent / "sources"


@pytest.fixture(scope="session")
def sources() -> Path:
    return SOURCES


@pytest.fixture(scope="session")
def ordo_2026() -> dict:
    return {d.date: d for d in ordo.parse_ordo_file(SOURCES / "ordo/2026/ordo.html")}


@pytest.fixture(scope="session")
def ordo_2027() -> dict:
    return {d.date: d for d in ordo.parse_ordo_file(SOURCES / "ordo/2027/ordo.html")}


@pytest.fixture(scope="session")
def epub() -> Path:
    value = os.environ.get(EPUB_ENV)
    if not value or not Path(value).is_file():
        pytest.skip(f"set {EPUB_ENV} to the Ignatius RSV-2CE .epub")
    return Path(value)


@pytest.fixture(scope="session")
def epub_dir(epub: Path):
    with tempfile.TemporaryDirectory(prefix="daily-office-test-epub-") as scratch:
        yield unpack_epub(epub, Path(scratch))


@pytest.fixture(scope="session")
def index(epub_dir: Path) -> bible.BibleIndex:
    return bible.build_index(epub_dir)
