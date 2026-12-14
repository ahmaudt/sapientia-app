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
    XCTAssertEqual(
      rows(now: at(7))[1],
      .dailyOffice(
        DailyOfficeHomeRow(office: .matins, title: "Morning Prayer — Matins", timeLabel: "10:30")))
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

  /// An hour owed now outranks an office still to come.
  func testSummaryNamesTheOfficeOwedNow() {
    DailyOfficeSettings.setEnabled(true, for: .evensong)
    store.record(.terce, on: day, at: at(9, 4))
    XCTAssertEqual(summary(now: at(12, 30)), "One of three kept · Sext now")
  }

  func testSummaryWhenTheDayIsComplete() {
    for hour in LittleHour.allCases {
      store.record(hour, on: day, at: at(9))
    }
    XCTAssertEqual(summary(now: at(16)), "All three hours kept.")
  }

  func testSummaryWhenTheLittleHoursAreKeptAndEveningPrayerIsToCome() {
    DailyOfficeSettings.setEnabled(true, for: .evensong)
    for hour in LittleHour.allCases {
      store.record(hour, on: day, at: at(9))
    }
    XCTAssertEqual(summary(now: at(16)), "All three hours kept · Evensong at 17:30")
    XCTAssertEqual(summary(now: at(18)), "All three hours kept.")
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

  /// With the Little Hours off there is nothing to count kept, but an office
  /// with a reminder still has a time worth naming.
  func testSummaryWithOnlyMorningAndEveningPrayerSet() {
    for hour in LittleHour.allCases {
      LittleHoursSettings.setEnabled(false, for: hour)
    }
    DailyOfficeSettings.setEnabled(true, for: .matins)
    DailyOfficeSettings.setEnabled(true, for: .evensong)

    XCTAssertEqual(summary(now: at(7)), "Matins at 8:45")
    XCTAssertEqual(summary(now: at(12)), "Evensong at 17:30")
    XCTAssertEqual(summary(now: at(18)), "Nothing more is due today.")
  }
}
