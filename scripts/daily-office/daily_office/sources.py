"""Fetch and cache every external source the Daily Office build reads.

Adapted from the St. Bede Guild Reader pipeline (StBedeReader/pipeline/sources.py):
the same rule holds -- a cached source is never re-fetched without ``--refresh``,
so a build is reproducible and does not depend on a third-party site being up.
Where St. Bede caches one year's Ordo, this caches a fixed registry of pages and
records each one's URL, fetch time and SHA-256 in ``sources/manifest.json``.

The registry is deliberately small and every entry has one job:

* ``ordo/<YEAR>/ordo.html`` -- the official Ordo: psalms and lessons per day.
* ``covert/...`` -- prayer.covert.org, used ONLY for the fixed order (the
  ordinary texts) and for the rules its JavaScript applies to choose canticles,
  invitatory and Marian antiphon.
* ``psalter/1928/...`` -- the Coverdale psalter of the 1928 American BCP (the
  edition the psalm texts are taken from; see README for the evidence).
* ``psalter/1662/...`` -- the 1662 psalter, read only to cross-check verse
  numbering against an independent transcription.
* ``bcp/1928/...``, ``bcp/1662/...`` -- Morning and Evening Prayer of the two
  Prayer Books, read only by the tests that check covert's ordinary texts
  against their public-domain originals.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
import urllib.request
from datetime import UTC, datetime
from pathlib import Path

PACKAGE_ROOT = Path(__file__).resolve().parent.parent
SOURCES_DIR = PACKAGE_ROOT / "sources"
MANIFEST = SOURCES_DIR / "manifest.json"
REQUEST_TIMEOUT = 30

JUSTUS_1928 = "https://justus.anglican.org/resources/bcp/1928/"
ESKIMO_1662 = "https://www.eskimo.com/~lhowell/bcp1662/"

#: cache path (relative to sources/) -> URL
REGISTRY: dict[str, str] = {
    "ordo/2027/ordo.html": "http://ordo.covert.org/cspordo/2027/",
    "covert/index.html": "http://prayer.covert.org/",
    "covert/include/prayerscripts.js": "http://prayer.covert.org/include/prayerscripts.js",
    "covert/include/antiphons.js": "http://prayer.covert.org/include/antiphons.js",
    "covert/cycle.js": "http://prayer.covert.org/cycle.js",
    # covert's own transcription of the 1928 psalter: read only by the tests,
    # as an independent second copy to corroborate the justus transcription.
    **{
        f"covert/Psalter/Bk{n}.html": f"http://prayer.covert.org/Psalter/Bk{n}.html"
        for n in range(1, 6)
    },
    "psalter/1928/Psalms1.htm": JUSTUS_1928 + "Psalms1.htm",
    "psalter/1928/Psalms2.htm": JUSTUS_1928 + "Psalms2.htm",
    "psalter/1928/Psalms3.htm": JUSTUS_1928 + "Psalms3.htm",
    **{
        f"psalter/1662/psalms_{n}.html": ESKIMO_1662 + f"psalter/psalms_{n}.html"
        for n in range(1, 6)
    },
    "bcp/1928/MP.htm": JUSTUS_1928 + "MP.htm",
    "bcp/1928/EP.htm": JUSTUS_1928 + "EP.htm",
    "bcp/1662/morning.html": ESKIMO_1662 + "daily/morning.html",
    "bcp/1662/evening.html": ESKIMO_1662 + "daily/evening.html",
    # Easter Day's collects, which print the Easter Anthems (Pascha nostrum):
    # the justus 1928 Propers exist only as a PDF.
    "bcp/1662/easter.html": ESKIMO_1662 + "communion/easter.html",
}

#: Sources cached by another route, recorded in the manifest as such. The 2026
#: Ordo is the exact file the St. Bede pipeline built from; it is copied rather
#: than re-fetched so both projects parse the same bytes.
COPIED: dict[str, dict[str, str]] = {
    "ordo/2026/ordo.html": {
        "url": "http://ordo.covert.org/cspordo/2026/",
        "fetched_at": "2026-09-06T23:24:37.880626+00:00",
        "via": "StBedeReader/sources/2026/ordo.html",
    },
}


class SourceError(RuntimeError):
    """Raised when a source cannot be obtained or is missing from the cache."""


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_manifest() -> dict[str, dict[str, object]]:
    if not MANIFEST.exists():
        return {}
    return json.loads(MANIFEST.read_text(encoding="utf-8"))


def path(relative: str) -> Path:
    """The cached file for a registry entry; raises if it was never fetched."""
    found = SOURCES_DIR / relative
    if not found.exists():
        raise SourceError(
            f"{relative} is not cached. Run `uv run python -m daily_office.sources`."
        )
    return found


def _download(url: str) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": "daily-office-build"})
    try:
        with urllib.request.urlopen(request, timeout=REQUEST_TIMEOUT) as response:
            return response.read()
    except Exception as exc:  # noqa: BLE001 - every failure reads the same way
        raise SourceError(f"could not fetch {url}: {exc}") from exc


def fetch_all(refresh: bool = False) -> dict[str, dict[str, object]]:
    """Ensure every registry entry is cached, and rewrite the manifest."""
    manifest = load_manifest()
    for relative, url in REGISTRY.items():
        target = SOURCES_DIR / relative
        if target.exists() and not refresh and relative in manifest:
            continue
        body = _download(url)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(body)
        manifest[relative] = {
            "url": url,
            "fetched_at": datetime.now(UTC).isoformat(timespec="seconds"),
            "bytes": len(body),
            "sha256": hashlib.sha256(body).hexdigest(),
        }
    for relative, meta in COPIED.items():
        target = path(relative)
        manifest[relative] = {
            **meta,
            "bytes": target.stat().st_size,
            "sha256": sha256(target),
        }
    MANIFEST.write_text(
        json.dumps(dict(sorted(manifest.items())), indent=2) + "\n", encoding="utf-8"
    )
    return manifest


def verify() -> list[str]:
    """Every cached file must still hash to what the manifest recorded."""
    problems: list[str] = []
    manifest = load_manifest()
    for relative in [*REGISTRY, *COPIED]:
        meta = manifest.get(relative)
        if meta is None:
            problems.append(f"{relative}: not in the manifest")
            continue
        target = SOURCES_DIR / relative
        if not target.exists():
            problems.append(f"{relative}: missing from the cache")
        elif sha256(target) != meta["sha256"]:
            problems.append(f"{relative}: bytes changed since {meta['fetched_at']}")
    return problems


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m daily_office.sources",
        description="Fetch and cache the Daily Office build's external sources.",
    )
    parser.add_argument("--refresh", action="store_true", help="re-download all")
    args = parser.parse_args(argv)
    try:
        manifest = fetch_all(refresh=args.refresh)
    except SourceError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    for relative, meta in manifest.items():
        print(f"{relative}: {meta['url']} ({meta['fetched_at']})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
