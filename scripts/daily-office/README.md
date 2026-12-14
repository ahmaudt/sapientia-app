# Daily Office data

Builds `Sapientia/Resources/Liturgy/daily-office.json`, the bundle behind
Morning and Evening Prayer, from cached sources. The contract is in
`docs/plans/2026-12-13-morning-evening-prayer.md`.

```sh
cd scripts/daily-office
export DAILY_OFFICE_BIBLE_EPUB=/path/to/the/Ignatius/RSV-2CE.epub
uv run python -m daily_office.build   # writes the bundle; exits 1 on any anomaly
uv run pytest                         # integration tests skip without the ePub
uv run python -m daily_office.sources # fetch any source missing from sources/
```

## Sources

| What | From | Used for |
|------|------|----------|
| Ordo 2027 (`sources/ordo/2027`) | ordo.covert.org | every day's psalms, lessons, title, First Evensong, Te Deum |
| Ordo 2026 (`sources/ordo/2026`) | copied from St. Bede's cache | tests only |
| RSV-2CE ePub | supplied at build time, never committed | the cited lessons only |
| 1928 psalter (`sources/psalter/1928`) | justus.anglican.org | the psalter (Coverdale, 1928 American) |
| covert snapshot (`sources/covert`) | prayer.covert.org | fixed order, canticle/invitatory/antiphon rules, a second psalter transcription |
| 1928 and 1662 offices, 1662 psalter (`sources/bcp`, `sources/psalter/1662`) | justus.anglican.org, eskimo.com | tests: checks on the fixed order and psalter |

`sources/manifest.json` records each file's URL, fetch time and sha256; the
build refuses to run if a cached file no longer matches it.

## Guarantees

- Every day in coverage is complete, or the build writes `anomalies.json` and
  exits 1 without touching the bundle. A reading is never guessed: a hole in a
  verse run, a missing chapter or an unknown book is an anomaly. Verses the
  RSV-2CE prints only as footnotes are listed in `extract.RSV_OMITTED`.
- `build-report.json` records the choices the build made: the first option of
  each "or", the days where covert's Te Deum rule disagrees with the Ordo (the
  Ordo wins), the Cathedral and Canadian rows set aside, and where each
  ordinary text came from.
- `tests/test_ordinary.py` compares each fixed-order text with its 1928 or
  1662 original. Every difference is listed with its reason; a new difference
  or a stale allowance fails. Texts with no public-domain original are pinned in
  `tests/fixtures/ordinary-verbatim.json`.
- The build is deterministic: the same sources and ePub give the same bytes.

`ordo.py`, `citation.py`, `bible.py`, `extract.py` and `sources.py` began as
copies of St. Bede's pipeline; each says so at the top, and the changes are
noted inline.
