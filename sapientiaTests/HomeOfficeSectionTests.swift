import XCTest

@testable import sapientia

/// Task 9 — the Home section, "The Daily Office".
///
/// The Little Hours rows are a condensed view of the same rows The Hours
/// screen shows, so most of their behaviour is asserted in `TheHoursViewTests`.
/// What matters here is that they really are the *same* derivation, and that
/// Morning and Evening Prayer join them exactly when their reminders are on.
final class HomeOfficeSectionTests: XCTestCase {

  private var calendar: Calendar!
  private var store: KeptHoursStore!

  private let day = HomeOfficeSectionTests.makeDate(2026, 8, 27)

  private static func makeDate(_ y: Int, _ m: Int, _ d: Int, _ h: Int = 12, _ min: Int = 0) -> Date
  {
    var calendar = Calendar(identifier: .gregorian)
    calendar.timeZone = TimeZone(identifier: "America/Edmonton")!
    var components = DateComponents()
    components.year = y
    components.month = m
    components.day = d
    components.hour = h
    components.minute = min
    return calendar.date(from: components)!
  }

  private func at(_ hour: Int, _ minute: Int = 0) -> Date {
    Self.makeDate(2026, 8, 27, hour, minute)
  }

  private func rows(now: Date) -> [HomeOfficeRow] {
    HomeOfficeSectionModel.rows(on: day, now: now, store: store, calendar: calendar)
  }

  private func summary(now: Date) -> String {
    HomeOfficeSectionModel.summary(on: day, now: now, store: store, calendar: calendar)
  }

  /// The Morning and Evening Prayer rows Home shows.
  private func officeRows(now: Date) -> [DailyOfficeRow] {
    rows(now: now).compactMap { row -> DailyOfficeRow? in
      if case .dailyOffice(let office) = row { return office }
      return nil
    }
  }

  /// Rows reduced to what the reader sees first: the office's name.
  private func titles(now: Date) -> [String] {
    rows(now: now).map { row in
      switch row {
      case .littleHour(let hour): return hour.title
      case .dailyOffice(let office): return office.title
      }
    }
  }

  override func setUp() {
    super.setUp()
    calendar = Calendar(identifier: .gregorian)
    calendar.timeZone = TimeZone(identifier: "America/Edmonton")!
    store = KeptHoursStore(calendar: calendar)
    store.reset()
    LittleHoursSettings.reset()
    DailyOfficeSettings.reset()
  }

  override func tearDown() {
    store.reset()
    LittleHoursSettings.reset()
    DailyOfficeSettings.reset()
    store = nil
    calendar = nil
    super.tearDown()
  }

  // MARK: - Rows

  /// The guarantee that matters: Home and The Hours read from one function.
  func testHomeLittleHourRowsAreIdenticalToTheHoursScreenRows() {
    DailyOfficeSettings.setEnabled(true, for: .matins)
    store.record(.terce, on: day, at: at(9, 4))

    let now = at(12, 30)
    let hoursScreen = LittleHoursRowModel.rows(
      on: day, now: now, store: store, calendar: calendar)
    let homeLittleHours = rows(now: now).compactMap { row -> LittleHourRow? in
      if case .littleHour(let hour) = row { return hour }
      return nil
    }

    XCTAssertEqual(homeLittleHours, hoursScreen)
  }

  /// The same guarantee for Morning and Evening Prayer: Home lists The Hours'
  /// own rows for the offices whose reminder is on.
  func testHomeOfficeRowsAreIdenticalToTheHoursScreenRows() {
    DailyOfficeSettings.setEnabled(true, for: .matins)
    DailyOfficeSettings.setEnabled(true, for: .evensong)
    store.record(.matins, on: day, at: at(8, 51))

    let now = at(18)
    let hoursScreen = DailyOfficeRowModel.rows(
      on: day, now: now, store: store, calendar: calendar)
    XCTAssertEqual(officeRows(now: now), hoursScreen)
  }

  /// The reported defect: a kept office shows when it was prayed, as a kept
  /// Little Hour does.
  func testHomeShowsWhenMorningPrayerWasPrayed() {
    DailyOfficeSettings.setEnabled(true, for: .matins)
    store.record(.matins, on: day, at: at(8, 51))

    let matins = officeRows(now: at(10)).first
    XCTAssertEqual(matins?.state, .kept)
    XCTAssertEqual(matins?.trailingLabel, "Prayed 8:51")
  }

  func testAnOfficeOwedNowOffersToBePrayed() {
    DailyOfficeSettings.setEnabled(true, for: .evensong)
    XCTAssertEqual(officeRows(now: at(17)).first?.state, .upcoming)
    XCTAssertEqual(officeRows(now: at(18)).first?.state, .current)
  }

  /// Reminders for Morning and Evening Prayer are opt-in; without them the
  /// section is the Little Hours alone, as before.
  func testMorningAndEveningPrayerAreAbsentWithoutReminders() {
    XCTAssertEqual(
      titles(now: at(7)),
      ["Midmorning — Terce", "Midday — Sext", "Midafternoon — None"])
  }

  func testOfficesWithRemindersJoinTheLittleHoursInClockOrder() {
    DailyOfficeSettings.setEnabled(true, for: .matins)
    DailyOfficeSettings.setEnabled(true, for: .evensong)

    XCTAssertEqual(
      titles(now: at(7)),
      [
        "Morning Prayer — Matins", "Midmorning — Terce", "Midday — Sext",
        "Midafternoon — None", "Evening Prayer — Evensong",
      ])
  }

  func testOnlyTheOfficeWithAReminderIsShown() {
    DailyOfficeSettings.setEnabled(true, for: .evensong)

    XCTAssertEqual(titles(now: at(7)).last, "Evening Prayer — Evensong")
    XCTAssertFalse(titles(now: at(7)).contains("Morning Prayer — Matins"))
  }

  /// A reminder moved later in the day moves the row with it.
  func testAnOfficeRowFollowsItsReminderTime() {
    DailyOfficeSettings.setEnabled(true, for: .matins)
    DailyOfficeSettings.setMinutes(10 * 60 + 30, for: .matins)

    XCTAssertEqual(
      titles(now: at(7)),
      [
        "Midmorning — Terce", "Morning Prayer — Matins", "Midday — Sext",
        "Midafternoon — None",
      ])
    XCTAssertEqual(officeRows(now: at(7)).first?.trailingLabel, "10:30")
  }

  /// Compline has a scheduler but no reader, so even an enabled preference
  /// must not put an unopenable row on Home.
  func testComplineIsNeverShown() {
    DailyOfficeSettings.setEnabled(true, for: .compline)

    XCTAssertEqual(rows(now: at(7)).count, 3)
  }

  // MARK: - Summary

  func testTheSectionSummarisesTheDay() {
    XCTAssertEqual(summary(now: at(7)), "None kept yet · Terce at 9:00")
  }

  func testSummaryNamesMorningPrayerWhenItIsNext() {
    DailyOfficeSettings.setEnabled(true, for: .matins)
    XCTAssertEqual(summary(now: at(7)), "None kept yet · Matins at 8:45")
  }

  /// An hour owed now outranks an office still to come, and an office with a
  /// reminder counts toward the day.
  func testSummaryNamesTheOfficeOwedNow() {
    DailyOfficeSettings.setEnabled(true, for: .evensong)
    store.record(.terce, on: day, at: at(9, 4))
    XCTAssertEqual(summary(now: at(12, 30)), "One of four kept · Sext now")
  }

  func testSummaryWhenTheDayIsComplete() {
    for hour in LittleHour.allCases {
      store.record(hour, on: day, at: at(9))
    }
    XCTAssertEqual(summary(now: at(16)), "All three hours kept.")
  }

  func testSummaryCountsEveningPrayerUntilItIsKept() {
    DailyOfficeSettings.setEnabled(true, for: .evensong)
    for hour in LittleHour.allCases {
      store.record(hour, on: day, at: at(9))
    }
    XCTAssertEqual(summary(now: at(16)), "Three of four kept · Evensong at 17:30")
    XCTAssertEqual(summary(now: at(18)), "Three of four kept · Evensong now")

    store.record(.evensong, on: day, at: at(18, 10))
    XCTAssertEqual(summary(now: at(19)), "All four hours kept.")
  }

  func testSummaryCountsOnlyEnabledHours() {
    LittleHoursSettings.setEnabled(false, for: .nones)
    store.record(.terce, on: day, at: at(9))
    store.record(.sext, on: day, at: at(12))
    // Two of two, phrased as English rather than "All two hours kept."
    XCTAssertEqual(summary(now: at(16)), "Both hours kept.")
  }

  func testSummaryWithASingleEnabledHour() {
    for hour in [LittleHour.terce, .sext] {
      LittleHoursSettings.setEnabled(false, for: hour)
    }
    store.record(.nones, on: day, at: at(15))
    XCTAssertEqual(summary(now: at(16)), "The hour is kept.")
  }

  func testSummaryWhenEveryHourIsSwitchedOff() {
    for hour in LittleHour.allCases {
      LittleHoursSettings.setEnabled(false, for: hour)
    }
    XCTAssertEqual(summary(now: at(12)), "No hours are set.")
  }

  func testSummaryWithOnlyMorningAndEveningPrayerSet() {
    for hour in LittleHour.allCases {
      LittleHoursSettings.setEnabled(false, for: hour)
    }
    DailyOfficeSettings.setEnabled(true, for: .matins)
    DailyOfficeSettings.setEnabled(true, for: .evensong)

    XCTAssertEqual(summary(now: at(7)), "None kept yet · Matins at 8:45")
    XCTAssertEqual(summary(now: at(12)), "None kept yet · Matins now")

    store.record(.matins, on: day, at: at(9))
    XCTAssertEqual(summary(now: at(12)), "One of two kept · Evensong at 17:30")

    store.record(.evensong, on: day, at: at(18))
    XCTAssertEqual(summary(now: at(19)), "Both hours kept.")
  }
}
