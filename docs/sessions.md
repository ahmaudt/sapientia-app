# Session log

A running summary of coding sessions, newest first. See `AGENTS.md` for what belongs in an entry.

## 2026-12-16 — The office reader can turn back a page

**Shipped** — `fix/office-reader-back-navigation` squashed to `develop` (`a35520f`);
`release/1.3.4` uploaded 1.3.4 (2) to TestFlight (delivery `45efb3ff-0ba9-4502-8669-1676c1208a16`).
The user's long-pending `.gitignore` line (`.worktrees/`) committed separately (`6d09b87`).

- Every page of the office but the first now has a chevron at the left of the footer, beside
  Continue or Amen, that turns back one page. It lives in the shared `OfficeReaderFooter`, so
  the Little Hours and Morning and Evening Prayer both have it. `OfficeReaderPage.canGoBack`
  carries the rule, tested for Terce, Sext (whose devotion is the first page) and Evensong.

**Decided**

- Not a regression: the reader designs and the Little Hours plan gave only Continue, so a page,
  once turned, could never be read again.
- A plain chevron rather than an outlined "Back" button: it sits beside the full-width Amen
  without a mismatched height and adds little to a footer whose progress note already wraps on
  narrow phones.

**Open**

- Unit suite green (358 passed). The reader itself was not exercised by the agent: no screen
  access, and an in-process accessibility probe found no tree without VoiceOver running. The
  user checks the chevron by hand.

## 2026-12-15 — Morning and Evening Prayer kept like the Little Hours

**Shipped** — `fix/daily-office-completion-tracking` squashed to `develop` (`502187e`);
`release/1.3.3` uploaded 1.3.3 (2) to TestFlight (delivery `587a5263-4140-421f-89d7-b0de9f4a5e6d`).

- Amen in Morning or Evening Prayer now records the office in `KeptHoursStore` (new `DailyOffice`
  overloads, same dictionary). Home and The Hours show "Prayed 8:51", "Pray" when owed, the time
  when still to come, and dimmed when the reminder is off (The Hours only; Home still lists them
  only with a reminder). The Home summary counts them.
- A kept office's notification is skipped that day, as for the Little Hours.
- The week grid gains a Matins row above and an Evensong row below, when the reminder is on or
  the office was prayed that week. Each office follows its own Sunday setting; the denominator now
  counts owed cells.
- `LittleHourRowView` and `DailyOfficeRowView` became one `OfficeRowView`.

**Decided**

- "Owed now" is judged separately for each family. An unprayed Matins (perhaps said at the parish)
  must never take the "Pray" button away from the Little Hour owed.
- No computer use and no simulator screenshots: the user has sensitive data on this machine and
  checks the UI by hand.

**Open**

- Xcode updated to 27.3 without its first-launch components (`CoreSimulator is out of date`), so
  no simulator ran until the user ran `sudo xcodebuild -runFirstLaunch` in their own Terminal
  (`!` in the session cannot prompt for a password). Then `make test`: 356 passed, 0 failed.
- The app itself has not been exercised on a device or simulator by the agent; the user is
  checking it by hand from the TestFlight build.
- Stale comment in `OfficeNotificationScheduler` (lines 17-22) still says Matins and Evensong have
  nothing to open.

## 2026-12-14 — Home shows Morning and Evening Prayer

**Shipped** — `feature/home-daily-office` squashed to `develop` (`39a4547`); `release/1.3.2`
uploaded 1.3.2 (2) to TestFlight (delivery `efd349ca-0375-4b86-b81d-b95942f6fd3c`).

- Home's office section is now "The Daily Office" (was "The Little Hours"). Morning and Evening
  Prayer appear in it, ordered by time among the Little Hours, but only when their reminder is
  on. Tapping one opens `DailyOfficeReaderView`.
- `LittleHoursSection` was renamed to `HomeOfficeSection`, and its tests to
  `HomeOfficeSectionTests`. Little Hours rows still come from `LittleHoursRowModel`.

**Decided**

- Morning and Evening Prayer rows show only their reminder time, with no kept or "Pray" state,
  because those offices are not recorded in `KeptHoursStore`. The summary still counts only the
  Little Hours as kept. Its "next" clause names Matins or Evensong when one is the next office to
  come ("None kept yet · Matins at 8:45").
- Little Hours with their reminder off are still listed (dimmed), as before. Only Morning and
  Evening Prayer are filtered by reminder.

**Open** — Tapping a Morning or Evening Prayer row on Home has not been tried on a device.

## 2026-12-14 — Reminders for Morning and Evening Prayer

**Shipped** — `feature/morning-evening-reminders` squashed to `develop`; `release/1.3.1` uploaded
1.3.1 (2) to TestFlight (delivery `e152975c-49bf-46bc-be76-7b03c80a84ed`).

- Reminders now has a "Morning and Evening Prayer" section above the Little Hours: a time and a
  switch for each office (8:45 and 17:30 by default), plus "On Sundays" once either is on.
- `DailyOfficeNotificationScheduler` is wired in: it reschedules on launch, on returning to the
  foreground, when a session starts or stops, and on every edit.
- Session cleanup (`TimersUtil.preservedPrefixes`) now spares `daily-` notices. Its comment said
  it already did; it did not.

**Decided**

- These reminders are **opt-in** (`DailyOfficeSettings.isEnabled` defaults to false, previously
  true), so updating the app does not start ringing offices nobody asked for. Compline is still
  scheduled by the same code but has no switch, so it stays off.
- The Little Hours' Sunday switch is renamed "Little Hours on Sundays", because the offices now
  have their own.

## 2026-12-13 — Morning and Evening Prayer, released as 1.3.0

**Shipped** — `feature/morning-evening-prayer` (`cd280a5`) squashed to `develop` as `b7ab5ec`;
`release/1.3.0` uploaded 1.3.0 (2) to TestFlight (delivery `d2660dfe-eede-484a-bd07-8037fd3c32f5`).

- Morning Prayer (Matins) and Evening Prayer (Evensong) in the office reader, from a new section
  on The Hours. Ten pages each: preparation, responsory and invitatory, the psalms, two lessons
  each followed by its canticle, creed and prayers, the collects; Evensong ends on the Marian
  antiphon.
- `scripts/daily-office/` builds `daily-office.json` the St. Bede way: every day in coverage is
  complete or listed in `anomalies.json`, which fails the build. 2026-11-29 to 2027-12-31, 398
  days, 1,232 passages, 0 anomalies; deterministic, and a fresh clone rebuilds it byte for byte.
- Sources: the 2027 Ordo for what is appointed; RSV-2CE from the Ignatius ePub for the lessons;
  the 1928 BCP Coverdale psalter (all 59 verses of Pss 120–128 already in `offices-data.js` match
  1928, 13 differ from 1662); covert.org only for the fixed order, each text checked against its
  1928/1662 original with an explicit allowlist.

**Decided**

- covert.org supplies only what does not change day to day. Its gaps in the Little Hours (the
  Angelus named but not printed) are why.
- RSV-2CE for the TestFlight beta only. Before the App Store: permission from the NCC and
  Ignatius, or a public-domain translation. The acknowledgements claim no permission.
- The Ordo's psalms are used, not covert's 30-day cycle; the Ordo is the primary source and the
  lectionary permits either. In "or" cells the first option is taken (43 days,
  `build-report.json`).
- Morning and Evening Prayer record nothing at Amen and stay out of the week grid, whose
  denominator counts the Little Hours.
- `scripts/daily-office/sources/**` is stored byte-exact (`.gitattributes -text`): the manifest's
  sha256 checks would fail on a line-ending-normalised checkout.

**Open**

- The bundle ends 2027-12-31; the 2028 Ordo must be added before Advent 2027.
- The general confession and collect for grace wording is covert's; not yet checked against a
  printed DW:DO.

## 2026-12-13 — The prayer-book redesign, released as 1.2.0

**Shipped** — `feature/prayer-book-redesign` (`4d66994`) squashed to `develop` as `56aee28`;
`release/1.2.0` bumps the version and uploaded 1.2.0 (2) to TestFlight (delivery
`a7017c6b-3184-416e-bc12-20fdebc660d8`).

- The design is the "Sapientia redesign" Claude Design canvas (97 boards, every screen), drawn
  from the St. Bede Guild Reader: vellum by day, Compline by night, rubric red for labels and the
  marks of the office, steel for actions, gold as ornament only.
- EB Garamond (static instances cut from the OFL variable font) and Cinzel replace Barlow.
  `garamondScale` (1.1) keeps the Barlow-tuned call-site sizes reading at the same size.
- Old token names survive as roles (`accent` steel fill, `accent700` action type, `accent900`
  the rite ground), so most screens changed by palette alone. The office reader moved off the rite
  ground onto the reading ground, like the St. Bede reader; prayer, scan and durations stay dark.
- `ActionButton`, `RoundedButton` and `SectionTitle` now draw the theme's styles, and the root
  view sets Garamond and steel as the default font and tint, so fields and system controls follow.

**Decided**

- Labels are tracked capitals; actions are sentence case. Mixed-case kickers need an explicit
  `.textCase(.uppercase)` — `sapientiaKicker()` only tracks.
- The white band under the status bar was the window, not the scroll edge: the ground is now set
  behind the root view.

**Open**

- `make testflight`'s export failed with "Copy failed" because Homebrew's rsync 3.x shadows
  Apple's. The `export` recipe now puts `/usr/bin` first.
- External Beta App Review still has to be submitted by hand in App Store Connect.
- Morning and Evening Prayer are next.

## 2026-09-24 — Collect reminders that keep the saints (spec, verified)

**Shipped** — squash-merged to `develop` as `611cec4` (from `spec/collect-reminders-saints`, 7
commits). Plan `docs/plans/2026-09-24-collect-reminders-saints.md`, status VERIFIED. Before the
spec, the session also committed the outstanding `develop` work in five commits: `1460108`
(Little Hours ordering fix), `5efa252` (AGENTS.md canonical plus the Matins PRD), `c28a0e4`
(unwired Matins/Evensong/Compline scheduling, 3 of 38 tasks), `a780f32` (duration screen), and
`a4e7466` (shield mark).

- `OrdinariateCalendar.day(for:)` now ranks observances. A weekday saint governs with its own
  collect. A feast on an ordinary Sunday is abrogated, but Solemnities and Feasts of the Lord keep
  precedence. Holy Week, the Easter Octave, Ash Wednesday and Advent/Lent Sundays keep the
  temporale. Ascension Day carries its own observance. The home card, shield and Little Hours all
  read this one answer.
- `ordinariate-calendar.json` now has 252 observances from the Ordinariate ORDO (2025 and 2026, US
  coordination). Each carries a public-domain collect and a `collectSource` citing the book and the
  archive.org OCR line; `SanctoraleDatasetTests` enforces both.
- `CollectReminderScheduler` / `CollectReminderSettings` replace the 06:00 feast notice: "Today:
  The memorial of S. Dominic, Priest" plus the collect, 1–3 times a day, which-days filter, and an
  evening-before notice. The budget is 14 requests. Users who had the feast notice on migrate to
  every day at 06:00. The settings live in The Collect section on Reminders, and Settings has a
  Reminders row.

**Decided**

- **Sources.** The Anglican Missal (1921, `NOT_IN_COPYRIGHT` on archive.org) comes first: it
  already prints the Prayer Book collects for red-letter days, and justus.anglican.org blocks
  automated access. 1979 BCP Rite One (commonprayeronline.org) was approved by the user as the
  second source. Where the Missal gives a saint no collect, the entry uses the Common the Missal
  itself appoints. Post-1921 saints use a class Common with the name supplied. No Divine Worship
  text is bundled. Existing collects of untraceable source (Assumption, Immaculate Conception,
  SS. Peter & Paul, Presentation) were replaced.
- **Calendar data.** A single ORDO year prints transferred observances on the new date and impeded
  ones as unranked commemorations, so ranks were taken across both years, with a General Roman/US
  calendar fallback. The Chair of S. Peter is a Solemnity here (the Ordinariate's Solemnity of
  Title).
- **Budget over window.** The collect reminder is capped at 14 requests, not a fixed number of
  days (15 + 27 + 14 = 56 of iOS's 64). At the heaviest settings that covers about 3 days ahead;
  the Reminders screen says so.

**Open**

- The in-progress Matins/Evensong/Compline plan (`docs/plans/2026-09-04-...`) still refers to
  `FeastNotificationScheduler`, which is gone. Its remaining tasks should use
  `CollectReminderScheduler`, and must add the `daily-` prefix to `TimersUtil.preservedPrefixes`
  next to `collect-`.
- UI review advisories, not fixed: the app-wide 55% caption token is 3.6:1 (text needs 4.5:1);
  there is no Dynamic Type; screen 29's intro line ("one notice per hour") predates the collect
  reminder's multiple times.
- Collect texts were audited on a 20-entry sample against the OCR, not against page images
  throughout. OCR drop-capitals and split words were corrected by rule.
- A Debug build of `611cec4` is on the iPhone Bubo for hands-on testing; it replaces the
  TestFlight copy there until the next TestFlight build.

## 2026-09-23 — PRD: collect reminders that keep the saints

**Shipped** — `docs/prd/2026-09-23-saints-collect-reminders.md`, Status Final, committed on `develop`. No code.

**Decided**

- A saint's collect governs on non-protected weekdays, including Lent and Advent weekdays.
  Sundays, principal feasts, Holy Week and the Easter Octave keep their own.
- A feast on a Sunday is abrogated: the day is the Sunday of its season (e.g. "Trinity XV") and the
  feast goes unnamed. Solemnities and Feasts of the Lord keep precedence over the Sunday, per the
  Roman table of days. Among today's principal entries, this changes only the Conversion of
  S. Paul and Michaelmas.
- The sanctorale grows to the full North American Ordinariate calendar, with real ranks. Collects
  come from public-domain sources only (1662/1928 BCP, pre-1929 missals, plus a common-of-saints
  collect where there's no proper), each with its source recorded. Divine Worship's own texts are
  in copyright, and the USCCB grants online use of single daily Roman Missal collects only.
- One collect of the day across the app (home card, shield, Little Hours), so a notice never
  opens onto a different collect.
- The Feast day notice is absorbed into the new reminder. Users who had it on migrate to "every
  day, 06:00". The settings are which days, 1–3 times a day, and the evening before (20:00).

**Open** — ready for `/spec`. It depends on the uncommitted Matins/Evensong/Compline scheduler for
the 64-notification budget arithmetic. `prayer.covert.org` was unreachable, so how it handles
saints' collects is unchecked.

## 2026-09-23 — One type voice for the prayers

**Shipped** — committed on `develop` (the staged Little Hours fix below was left out of it).

- The office reader set spoken text in two families at nine sizes (Barlow 13–17, Barlow
  Condensed 19–24), so a single page jumped face and size between chapter, versicle and collect.
  Every spoken line — responsory, hymn, psalm, Gloria, chapter, versicle, collect, conclusion —
  now uses `prayerText(_ opacity:)` (Barlow Regular 18, leading 6); rubrics and notes use
  `rubricText()` (Barlow 14 at 0.45). Both live in `SapientiaTheme.swift`. The prayer
  interstitial uses `prayerText()` too.
- `Font.sapientiaDisplay` had no callers left and was removed. The `BarlowCondensed-Regular`
  font file is still bundled and still asserted by `SapientiaThemeTests`.
- Verified on the iPhone 17 simulator: Terce's opening, psalm and final pages render in the one
  voice. Unit suite passes. A Debug build is installed on the iPhone Bubo for
  hands-on review; it replaces the TestFlight copy there until the next TestFlight build.

**Decided**

- Prayer text is set in body Barlow, not Condensed: the design system gives Condensed to headings
  (`styles.css` h1–h6) and body to reading text, and long prose reads better uncondensed.
  Condensed stays with the kickers and V/R labels, which is the only family contrast left.
- Voice (officiant/people, psalm lead verse, Gloria, collect intro) is carried by the existing
  opacities alone; those values were kept as they were.

**Open** — sizes are still fixed points and do not follow Dynamic Type.

## 2026-09-23 — Little Hours: "Let us bless the Lord" before the faithful departed

**Shipped** — left staged by `/fix` (on `develop`, no worktree); committed later the same day at
the user's request, ahead of the collect-reminders spec.

- `OfficeReaderModel.finalPageSections()` now emits the conclusion ("Let us bless the Lord. /
  Thanks be to God.") *before* "May ✠ the souls of all the faithful departed…". The reader renders
  that list verbatim and all three hours share it, so Terce, Sext and None were all wrong.
- `OfficeReaderTests.testFinalPageOrdersItsSectionsAsTheRiteDoes` had encoded the wrong order,
  which is why nothing caught it; its expected order is corrected in place. Failed before the fix,
  passes after; full unit suite 276/276. Verified on a simulator via Maestro: Terce's final page
  shows the conclusion line above the faithful-departed prayer.

**Decided**

- Fixed at the one ordering point, not in the dataset: `little-hours.json` and
  `offices-data.js` store the two as independent fields with no order between them, so the
  generator needed no change.
- The 2026-08-27 plan's "…the faithful-departed prayer, and the conclusion — in that order"
  acceptance line is where the wrong order came from. Left as written — it is a dated plan record,
  not current documentation.

**Open**

- The RED run took ~10 min because the simulator's post-failure diagnostic collection timed out
  (600 s); the test itself took 0.3 s. A green run is ~25 s once built.

## 2026-09-04 — PRD for Matins/Evensong/Compline notices; AGENTS.md made canonical

**Shipped** — uncommitted working-tree changes only; nothing staged or committed this session.

- `docs/prd/2026-09-04-matins-evensong-compline-notices.md` — PRD for notice-only reminders for the
  three offices the app deliberately does not carry text for. Status Final, ready for `/spec`.
- `AGENTS.md` absorbed CLAUDE.md's four process sections and became the single instruction source;
  `CLAUDE.md` is now the 10-byte include `@AGENTS.md`.

**Decided**

- **Notices for Matins, Evensong and Compline, but no text and no reader.** Screen 29's "Matins and
  Evensong belong to the parish" was right about where the office belongs and wrong about what
  follows: belonging to the parish argues against shipping the *text*, not against ringing the
  *bell*. Universalis and iBreviary compete on completeness of bundled text; this inverts that.
- **"Matins", one `t`.** Reversed an earlier suggestion of "Mattins" after checking the source:
  `prayer.covert.org` — which `scripts/liturgy/` already generates the Little Hours from — is an
  approved implementation of *DW:DO **North American Edition***, which spells it "Morning Prayer
  (Matins)". "Mattins" is the Commonwealth Edition, a different book with different rubrics. The
  app's existing screen-29 copy was already correct.
- **Defaults 08:45 / 17:30 / 21:00.** The first two are that same community's published daily
  times, listed for all seven days — which independently corroborated the decision to default the
  new offices' Sunday switch *on*. Compline's 21:00 has no source behind it; every reference
  describes Compline as "before going to bed" rather than a canonical hour, so it is an admitted
  convention and the one users are most likely to change.
- **Body text names the day's liturgy, and that costs the cheap scheduling path.** A repeating
  `UNCalendarNotificationTrigger` costs one pending slot per office regardless of horizon but can
  only carry fixed text; daily-varying content forces a rolling reschedule. iOS's 64-request cap is
  therefore now binding — current worst case is already 44 (30 Little Hours + 14 feast) and three
  more offices at the existing 10-day window would be 74. Accepted deliberately: a notice that names
  the day earns the slots. `/spec` decides the allocation; the Little Hours' 10-day window may have
  to shorten alongside it.
- **`AGENTS.md` canonical over `CLAUDE.md`.** Pilot's sync hook blocked session completion because
  both files carried instructions and it refuses to guess a winner. The two never actually
  overlapped — CLAUDE.md was process, AGENTS.md was Swift style — so nothing was lost by merging.
  AGENTS.md wins because it is the portable Claude+Codex file; CLAUDE.md's path has a guard
  requiring *byte-exact* `@AGENTS.md`, which rejected a first attempt that differed only by a
  trailing newline.

**Corrected** — two stale claims found while merging, both verified against the repo:

- AGENTS.md said "This project currently does not have unit tests" — inherited from the Foqos era
  (PRs #310/#313) and false since well before the Little Hours work: 30 files in `sapientiaTests/`
  and three Makefile targets. It also listed no test command at all.
- CLAUDE.md said "Current release in progress: `release/1.0.0`" — 1.0.0 and 1.1.0 have both shipped
  and 1.1.1 is approved on TestFlight.

**Open**

- **Zero git tags exist**, across three shipped releases, while the OneFlow section states every
  commit on `main` is "tagged `x.y.z`". Left untouched — either the step is being skipped or the
  doc overstates intent, and that is a process call, not a doc bug.
- The PRD's Compline default time is unverified against a physical DW:DO copy, as is the naming;
  both rest on the approved online implementation the app already treats as its source.
- Nothing committed. The reconciliation and the PRD both sit in the working tree alongside
  pre-existing unrelated edits (`TimerDurationView.swift`, `StrategyManager.swift`, others).

## 2026-08-27 — Hotfix 1.1.1: Safari Private Browsing bypassed the website block

**Shipped** — `b2d6316`, merged to `release/1.1.0` (`8f2a9ef`) and `develop` (`17c8993`), uploaded
as **1.1.1 (2)**.

A tester reached a blocked site by opening a private tab. Root cause: `AppBlockerUtil` used
`webContent.blockedByFilter = .specific(domains)`, and `.specific` is the only `FilterPolicy` with
no counterpart in Screen Time's Web Content levels (Unrestricted / Limit Adult Websites / Only
Approved Websites). A bare blocklist leaves the restriction reading as unrestricted, and Safari
withdraws Private Browsing only at a *restricted* level. Blocks now go through `.auto`, the lowest
such level; `.specific` is no longer used anywhere, and a test asserts it can never be produced.

**Decided**

- **Accepted an unrequested adult filter as the price.** `.auto` also applies Apple's adult-content
  filter, which a profile with "Block Adult Websites" off did not ask for. There is no restricted
  level without it — that filter *is* what "Limit Adult Websites" means — so the only alternatives
  were inverting to an allow-list or leaving the hole open. The toggle's description was rewritten
  to say so, because after this change it no longer controls anything whenever a site is blocked,
  and its old copy claimed otherwise.
- **`WebContentPolicy` lives inside `AppBlockerUtil.swift`**, not its own file: that file is
  compiled into the widget, device-monitor and shield-action targets via membership exceptions, so
  a new file would have needed adding to each one — `project.pbxproj` surgery not worth doing in a
  hotfix.
- **Branched off `release/1.1.0`, not `main`.** OneFlow puts hotfixes on `main`, but `main` is still
  2.2.1 and has none of this code.

**Mistakes worth remembering**

- **The first diagnosis was wrong, and asking saved it.** The obvious asymmetry — picker-chosen
  domains become opaque tokens that reach only the Shield, never the filter — fit the symptom
  neatly. The tester had *typed* the domain, so that path was never involved. Confirming how the
  site was added took one question and avoided shipping a fix for the wrong bug.
- **Tried to switch branches while `make testflight` was archiving.** Git aborted the checkout
  because bump-build had `project.pbxproj` dirty, so nothing broke, but the develop merge silently
  did not happen and `git push origin develop` reported "Everything up-to-date" while pushing
  nothing. Don't run git alongside a background build.

**Facts worth not rediscovering**

- **The app can block its own update.** Installing the fix to the device failed with
  `Installation on this device is prohibited by ManagedConfiguration` — an active session with
  `enableBlockAppInstallation` sets `store.application.denyAppInstallation`, which refuses *all*
  installs including Xcode's and TestFlight's. **A tester with an active session cannot install the
  fix for the bug they reported.** The setting is opt-in (default false) and a clean stop clears it,
  but it deserves a rethink: scoping it, or exempting Sapientia's own updates.

**Verified**

- On device (iPhone 12 mini, iOS 26.6.1): typed domain blocked, "Block Adult Websites" off, session
  running — `reddit.com` **could not** be reached in a private tab. This is the confirmation the
  simulator could not give.

**Open**

- **1.1.1 (2) external is `READY_FOR_BETA_SUBMISSION`** — needs manual Beta App Review submission;
  the API key cannot do it.
- **1.1.0 (2) is sitting in `WAITING_FOR_BETA_REVIEW` and is now superseded.** Submitting 1.1.1
  instead is probably what's wanted, rather than shipping testers a build with the loophole.
- **1.0.0 (2) is still what external testers have installed.** Do not expire it until 1.1.1 clears
  review.

## 2026-08-27 — The Little Hours: Terce, Sext and None

**Shipped** — released as **1.1.0 (2)** to TestFlight

- `3548e4c` — ASC status hook and CLAUDE.md notes, carried over uncommitted from the 1.0.0 session.
- `703a0c5` — The Little Hours (38 files). Merged to `develop` as `2c47c3b`.
- `b5018e7` / `e1518ff` — version 1.1.0 on `release/1.1.0`, then build 2 for the manual upload.
- Uploaded 1.1.0 (2); App Store Connect reports VALID, internal testers in beta testing, external
  `READY_FOR_BETA_SUBMISSION`. **1.0.0 (2) was deliberately left VALID and in external testing** —
  last session's lesson was that expiring the old build before the new one clears review strands
  external testers with nothing installable.

- The three Little Hours are prayable in the app: a bundled dataset, a paged reader on the steel
  ground, three editable reminders, a kept-hours record, and a "The Little Hours" section on Home.
  15 new source files, 8 new test files, 233 tests green.
- Fixed a real pre-existing bug: `TimersUtil` deleted *every* pending notification that wasn't
  `feast-` prefixed, so office reminders would have been wiped the moment any session started —
  contradicting what the reminders screen promises. Renamed to `cancelNonSessionNotifications` with
  a `preservedPrefixes` list.

**Decided**

- **`develop` was fast-forwarded from 2.2.1 to the redesign tip**, then pushed (first `origin/develop`).
  It was a strict ancestor of `release/1.0.0` with zero commits of its own, so nothing was lost, and
  the 2.2.1 lineage remains reachable via `main`. Branching a feature off the old `develop` would
  have meant building on a tree with no `SapientiaTheme`, no `BlueprintStage` and no `Liturgy/`.
- **The bundle is generated, not transcribed.** `offices-data.js` → `build-little-hours.mjs` →
  `little-hours.json`, with `diff-office-text.py` verifying 189 text fields against source and
  proven to fail on a dropped asterisk. Hand-typing 100+ lines of liturgy was the largest avoidable
  risk in the whole change.
- **`offices-data.js` was not complete**, contrary to the premise we started from: it carries a
  rubric naming the Angelus and Regina Coeli, not their text. Both were taken from
  `prayer.covert.org/Sext/` and are the only content with no machine-checkable original — so they
  have explicit verbatim tests, including the `✠` in the Angelus collect.
- **The Gloria is said in two different forms**, settled over several passes: unpointed and
  continuous with the responsory at the opening (same display type as "O GOD, make speed to save
  us"), and pointed with asterisks, unlabelled, after each psalm — matching the pointed verses it
  closes. The source pages print only the psalm ones; the opening Gloria was added because it is the
  traditional shape of every hour, after checking all three pages and finding it absent.
- **The reader shows more than the mockups do.** Screen 28 omits the collect intro and the
  faithful-departed prayer; both are required content, so the reader renders them and the plan
  explicitly warns against "correcting" the screen toward the design.
- **Kept-hours live in app-group `UserDefaults`**, not SwiftData — one small dated fact per hour,
  no relations, no schema to migrate. The week grid's denominator is `enabledWeekdays ×
  enabledHours`; hardcoding ×3 would show a target a user who switched an hour off can never reach.
- **Notification window is 10 days, not 14.** iOS caps pending local notifications at 64 and
  silently drops the rest; 14 days × 3 hours plus the 14 feast notices left no room for session
  timers.

**Mistakes worth remembering**

- **A truncation bug shipped past 200+ green tests and was only caught by looking at a rendering.**
  None's collect ellipsised to "who livest and reignest…" — the same `b5daecb` failure mode, and
  the same fix (`fixedSize`). Worse: the test written to guard it *passed while the bug was
  visible*, because it compared whole-page height against one block's. Measure the block, not the page.
- **Two plan defects were caught by the review agents, not by me.** The page model said 5 pages but
  described 6 (chapter and collect share a screen), and the grid denominator hardcoded ×3 while the
  settings gave each hour its own toggle.
- **Simulator tap automation via AppleScript is not trustworthy** — the window moved between runs and
  Home's layout shifted when an alert resolved, so taps landed on the wrong controls. One such
  mis-tap produced a kept hour that looked like a serious bug; temporary `NSLog` probes proved the
  code was correct. Screens 25 and 29 are rendered through `UIHostingController` in
  `OfficeSnapshotTests` instead, which is deterministic.

**Open**

- **Not verified: a notification actually firing**, and **office notices surviving a session start**
  (the latter needs Screen Time, which the simulator cannot grant). Both are unit-tested. They join
  the Task 6 device check still outstanding from the layout-pass plan — one device pass could clear
  all three.
- **Beta App Review not submitted for 1.1.0 (2).** External shows `READY_FOR_BETA_SUBMISSION`; the
  ASC API key cannot submit it, so that step is manual in App Store Connect. Internal testers
  already have the build.
- **1.0.0 close-out is still open** and now overlaps a second release: tag `1.0.0`, merge
  `release/1.0.0` into `main`, delete it. `release/1.1.0` also needs tagging and merging to `main`
  and back to `develop` once its beta review clears. Two release branches are live at once.
- **`feature/little-hours` is merged but not deleted.**
- **Passiontide suppression of the Gloria Patri** is unimplemented: `prayer.covert.org/None/` says it
  is "restored beginning with Midafternoon Prayer on Holy Saturday" but never says where suppression
  begins, so this release always shows it.
- **The priest/deacon collect intro** ("The Lord be with you") is not shipped; only the lay form is.
- `docs/plans/` is gitignored, so the plan file does not travel with the branch.

## 2026-08-13 — Version restart to 1.0.0, onboarding fix, first TestFlight beta

**Shipped**

- `f531ad2` — Setup flow (screens 07–12) relaid out on `BlueprintStage`, tip jar removed, Acknowledgements screen added, version set to 1.0.0. Closed out the layout-pass plan.
- `b5daecb` — Fixed the opening screen truncating its three numbered steps, and bumped to build 2.
- `df25878` — Cleared the last Foqos version strings (test bundles were still 2.1.2; the About mockup still said 3.0.0).
- Branch renamed `release/3.0.0` → `release/1.0.0` and pushed to origin (first time this branch has existed remotely).
- Uploaded 1.0.0 (1) and then 1.0.0 (2) to TestFlight.
- Uncommitted at time of writing: `scripts/asc-status.rb`, `.claude/settings.json`, this log, and the CLAUDE.md sections describing them.

**Decided**

- **Version restarts at 1.0.0, not 1.0.** App Store Connect's record said "1.0" and the repo convention is `x.y.z`. Kept `1.0.0` because the branch and git tags use three components; ASC adopted the uploaded build's string automatically, since the version record was still in `PREPARE_FOR_SUBMISSION` with no build attached. No manual edit was needed after all.
- **The Mac target stays at `0.1`.** It versions independently through `release-mac.sh` and the Sparkle appcast; dragging it to 1.0.0 would misstate a released Mac app.
- **Did NOT delete and recreate the App Store Connect app record.** It was floated as a way to "start clean" at 1.0.0. Rejected: the App Store side was already clean (version record 1.0.0, `PREPARE_FOR_SUBMISSION`, never released) and the only 3.0.0 artifact was one expired TestFlight build, invisible to customers. Deleting permanently retires the bundle id `com.artempleton.sapientia`, which would force re-plumbing five targets **and a fresh Apple approval of the `com.apple.developer.family-controls` distribution entitlement** — the entitlement the whole product depends on.
- **The onboarding truncation was a layout defect, not a copy problem.** The step text is verbatim from the design. The hero block was the only flexible sibling in the outer `VStack`, so SwiftUI satisfied it first and compressed the steps, collapsing their `Text` views to one line. Fixed with `fixedSize` + `layoutPriority`, plus a scroll fallback so truncation is now structurally impossible. Verified by screenshotting the running app on a simulator matching the reporting device's resolution.

**Mistakes worth remembering**

- **Probed API permissions wrongly.** Posting a beta group with an empty name returned `409 name required`, which was read as "permission granted." Apple validates payloads *before* authorization, so the 409 never reached the auth check — a real name still returns `403`. A validation error proves nothing about permissions.
- **Expired 3.0.0 (1) before 1.0.0 cleared beta review**, which left external testers with no installable build at all and produced "No builds available." Expiry is irreversible. Sequence it the other way: get the replacement approved first.

**Open**

- **Beta review `WAITING_FOR_REVIEW`** for 1.0.0 (2). External testers get it on approval; a background poller was watching for the verdict.
- **Task 6 device check** from the layout-pass plan — the Set-aside Screen Time picker can't be exercised in the simulator (no Family Controls). Needs a pass on a real device.
- **`make lint` is broken** — the Makefile calls bare `swift-format`, which lives inside the Xcode toolchain. Use `xcrun swift-format` until fixed; `make check` is unusable meanwhile.
- **1.0.0 close-out pending** — tag `1.0.0`, merge `release/1.0.0` into `main` and back into `develop`, delete the branch. `develop` is still at 2.2.1 and has none of the redesign, so this merge-back is what unblocks future feature branches.
- **Daily Office + reminders** designed in Claude Design (project "Daily Office Prayer Reminders": `offices-data.js`; and `Sapientia Daily Office.dc.html` screens 25+). Agreed to plan it via `/spec` and to land it on a feature branch **after** 1.0.0 closes out.

**Apple/TestFlight facts worth not rediscovering**

- Every build needs its **own** Beta App Review; an earlier approval does not carry over.
- The App Store Connect API key can read TestFlight state and create/populate **internal** groups, but returns `403` for creating **external** groups and for submitting Beta App Review. Those stay manual.
- Apple forbids API keys from managing a build's **individual testers** entirely — use beta groups.
- `scripts/update-app-version.rb` forces `CURRENT_PROJECT_VERSION = 1` on a version bump (Xcode Cloud numbers builds itself). Manual uploads need `make bump-build`, added this session, now a prerequisite of `make testflight`.
