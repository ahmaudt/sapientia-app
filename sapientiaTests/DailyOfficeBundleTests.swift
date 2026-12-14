import XCTest

@testable import sapientia

/// The shipped `daily-office.json`: every day it covers must give a complete
/// Morning and Evening Prayer. This is the app-side half of the pipeline's
/// "complete or explained" gate: a day the pipeline let through with a hole
/// fails here before it can reach someone at prayer.
final class DailyOfficeBundleTests: XCTestCase {

  private static let calendar: Calendar = {
    var calendar = Calendar(identifier: .gregorian)
    calendar.timeZone = TimeZone(identifier: "America/Edmonton")!
    return calendar
  }()

  private static func date(fromKey key: String) -> Date? {
    let parts = key.split(separator: "-").compactMap { Int($0) }
    guard parts.count == 3 else { return nil }
    return calendar.date(
      from: DateComponents(year: parts[0], month: parts[1], day: parts[2], hour: 12))
  }

  private let book = DailyOfficeBook.bundled

  func testTheBundleLoads() {
    XCTAssertEqual(book.version, 1)
    XCTAssertFalse(book.days.isEmpty, "daily-office.json is missing or failed to decode")
    XCTAssertEqual(book.psalter.count, 150)
  }

  func testCoverageIsContiguousAndIncludesThisAdvent() throws {
    let first = try XCTUnwrap(Self.date(fromKey: book.coverage.first))
    let last = try XCTUnwrap(Self.date(fromKey: book.coverage.last))
    XCTAssertLessThanOrEqual(first, Self.date(fromKey: "2026-11-29")!)
    XCTAssertGreaterThanOrEqual(last, Self.date(fromKey: "2027-11-27")!)

    var day = first
    var missing: [String] = []
    let sequence = DailyOfficeSequence(book: book, calendar: Self.calendar)
    while day <= last {
      let key = sequence.key(for: day)
      if book.days[key] == nil { missing.append(key) }
      day = Self.calendar.date(byAdding: .day, value: 1, to: day)!
    }
    XCTAssertEqual(missing, [], "days inside coverage with no entry")
  }

  func testEveryDayGivesBothOfficesWhole() {
    let sequence = DailyOfficeSequence(book: book, calendar: Self.calendar)
    var incomplete: [String] = []
    for key in book.days.keys.sorted() {
      guard let date = Self.date(fromKey: key) else {
        incomplete.append("\(key): bad key")
        continue
      }
      if sequence.pages(for: .matins, on: date).isEmpty { incomplete.append("\(key) MP") }
      if sequence.pages(for: .evensong, on: date).isEmpty { incomplete.append("\(key) EP") }
    }
    XCTAssertEqual(incomplete, [])
  }

  func testEveryLessonHasText() {
    let empty = book.passages.filter { $0.value.paragraphs.joined().count < 20 }.keys.sorted()
    XCTAssertEqual(empty, [])
  }

  func testEveryPsalmIsPointed() {
    // Every verse of every psalm carries the asterisk pause.
    var unpointed: [String] = []
    for (number, psalm) in book.psalter {
      for (index, verse) in psalm.verses.enumerated() where !verse.contains("*") {
        unpointed.append("\(number):\(index + 1)")
      }
    }
    XCTAssertEqual(unpointed.sorted(), [])
  }
}
