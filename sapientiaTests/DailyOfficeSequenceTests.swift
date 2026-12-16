import XCTest

@testable import sapientia

/// Composing Morning and Evening Prayer from the bundle, against a small
/// fixture book so the rite's order is pinned independently of the data.
final class DailyOfficeSequenceTests: XCTestCase {

  private static let calendar: Calendar = {
    var calendar = Calendar(identifier: .gregorian)
    calendar.timeZone = TimeZone(identifier: "America/Edmonton")!
    return calendar
  }()

  private static func date(_ year: Int, _ month: Int, _ day: Int) -> Date {
    calendar.date(from: DateComponents(year: year, month: month, day: day, hour: 12))!
  }

  /// Saturday 19 December 2026; its Evensong is First Evensong of Advent IV.
  private static let saturday = date(2026, 12, 19)

  private static let requiredIDs = [
    "confession-bidding", "general-confession", "absolution", "mp-responsory", "ep-responsory",
    "venite", "jubilate", "pascha-nostrum", "te-deum", "benedictus-es", "benedicite",
    "benedictus", "magnificat", "nunc-dimittis", "apostles-creed", "lesser-litany",
    "lords-prayer", "mp-suffrages", "ep-suffrages", "collect-peace-mp", "collect-grace",
    "collect-peace-ep", "collect-aid", "grace", "alma-redemptoris", "ave-regina",
    "regina-coeli", "salve-regina",
  ]

  private static func text(_ id: String) -> OrdinaryText {
    OrdinaryText(
      title: id, subtitle: "", rubric: "",
      lines: [OrdinaryText.Line(speaker: "", text: "text of \(id)")], pointed: false)
  }

  private static func book(
    ordinary: [String: OrdinaryText] = Dictionary(
      uniqueKeysWithValues: requiredIDs.map { ($0, text($0)) }),
    ep: DailyOfficeDay.Office? = nil
  ) -> DailyOfficeBook {
    let psalter = Dictionary(
      uniqueKeysWithValues: (1...150).map {
        (String($0), PsalterPsalm(latin: "Latin \($0)", verses: (1...10).map { "verse \($0)" }))
      })
    let passages: [String: Passage] = [
      "Is 1:1-9": Passage(display: "Isaiah 1:1–9", book: nil, paragraphs: ["Isaiah text"]),
      "Mk 1:1-8": Passage(display: "Mark 1:1–8", book: nil, paragraphs: ["Mark text"]),
      "Is 2:1-5": Passage(display: "Isaiah 2:1–5", book: nil, paragraphs: ["Isaiah two"]),
      "Rv 1": Passage(display: "Revelation 1", book: nil, paragraphs: ["Revelation text"]),
    ]
    let mp = DailyOfficeDay.Office(
      psalms: [PsalmPortion(psalm: 1, from: nil, to: nil), PsalmPortion(psalm: 119, from: 3, to: 5)],
      lessons: ["Is 1:1-9", "Mk 1:1-8"], invitatory: "venite",
      canticles: ["benedictus-es", "benedictus"], collectDate: nil, antiphon: nil,
      phosHilaron: nil)
    let evening =
      ep
      ?? DailyOfficeDay.Office(
        psalms: [PsalmPortion(psalm: 4, from: nil, to: nil)],
        lessons: ["Is 2:1-5", "Rv 1"], invitatory: nil,
        canticles: ["magnificat", "nunc-dimittis"], collectDate: "2026-12-20",
        antiphon: "alma-redemptoris", phosHilaron: false)
    return DailyOfficeBook(
      version: 1,
      coverage: .init(first: "2026-11-29", last: "2027-12-31"),
      ordinary: ordinary, psalter: psalter, passages: passages,
      days: ["2026-12-19": DailyOfficeDay(title: "Advent Feria", mp: mp, ep: evening)])
  }

  private func sequence(_ book: DailyOfficeBook) -> DailyOfficeSequence {
    DailyOfficeSequence(book: book, gloria: "Glory be", calendar: Self.calendar)
  }

  private func headings(_ pages: [DailyOfficePage]) -> [String] {
    pages.map { page in
      switch page {
      case .ordinary(let heading, let texts): return "\(heading):\(texts.map(\.title))"
      case .psalm(let psalm, let index, let count, _): return "\(psalm.number) \(index)/\(count)"
      case .lesson(let ordinal, let passage, _, _): return "\(ordinal) \(passage.display)"
      case .collects(_, _, let texts): return "collects:\(texts.map(\.title))"
      }
    }
  }

  // MARK: - Order of the rite

  func testMorningPrayerOrder() {
    let pages = sequence(Self.book()).pages(for: .matins, on: Self.saturday)
    XCTAssertEqual(
      headings(pages),
      [
        "The Preparation:[\"confession-bidding\", \"general-confession\", \"absolution\"]",
        "The Responsory:[\"mp-responsory\", \"venite\"]",
        "Psalm 1 1/2",
        "Psalm 119:3–5 2/2",
        "The First Lesson Isaiah 1:1–9",
        "benedictus-es:[\"benedictus-es\"]",
        "The Second Lesson Mark 1:1–8",
        "benedictus:[\"benedictus\"]",
        "The Creed and the Prayers:[\"apostles-creed\", \"lesser-litany\", \"lords-prayer\", \"mp-suffrages\"]",
        "collects:[\"collect-peace-mp\", \"collect-grace\", \"grace\"]",
      ])
  }

  func testEveningPrayerOrderEndsWithTheMarianAntiphon() {
    let pages = sequence(Self.book()).pages(for: .evensong, on: Self.saturday)
    XCTAssertEqual(
      headings(pages),
      [
        "The Preparation:[\"confession-bidding\", \"general-confession\", \"absolution\"]",
        "The Responsory:[\"ep-responsory\"]",
        "Psalm 4 1/1",
        "The First Lesson Isaiah 2:1–5",
        "magnificat:[\"magnificat\"]",
        "The Second Lesson Revelation 1",
        "nunc-dimittis:[\"nunc-dimittis\"]",
        "The Creed and the Prayers:[\"apostles-creed\", \"lesser-litany\", \"lords-prayer\", \"ep-suffrages\"]",
        "collects:[\"collect-peace-ep\", \"collect-aid\", \"grace\"]",
        "The Antiphon:[\"alma-redemptoris\"]",
      ])
  }

  func testPhosHilaronFollowsTheResponsoryWhenAppointed() {
    var ordinary = Dictionary(uniqueKeysWithValues: Self.requiredIDs.map { ($0, Self.text($0)) })
    ordinary["phos-hilaron"] = Self.text("phos-hilaron")
    let ep = DailyOfficeDay.Office(
      psalms: [PsalmPortion(psalm: 4, from: nil, to: nil)], lessons: ["Is 2:1-5", "Rv 1"],
      invitatory: nil, canticles: ["magnificat", "nunc-dimittis"], collectDate: nil,
      antiphon: "alma-redemptoris", phosHilaron: true)
    let pages = sequence(Self.book(ordinary: ordinary, ep: ep))
      .pages(for: .evensong, on: Self.saturday)
    XCTAssertEqual(headings(pages)[1], "The Responsory:[\"ep-responsory\", \"phos-hilaron\"]")
  }

  // MARK: - The day's choices

  func testFirstEvensongSaysTheNextDaysCollect() {
    let liturgy = OrdinariateCalendar()
    let sunday = liturgy.day(for: Self.date(2026, 12, 20))
    let pages = sequence(Self.book()).pages(for: .evensong, on: Self.saturday)
    guard case .collects(let dayName, let collect, _) = pages[8] else {
      return XCTFail("page 9 is not the collects")
    }
    XCTAssertEqual(dayName, sunday.dayName)
    XCTAssertEqual(collect, sunday.collect.text)
  }

  func testMorningPrayerSaysTheDaysOwnCollect() {
    let saturday = OrdinariateCalendar().day(for: Self.saturday)
    let pages = sequence(Self.book()).pages(for: .matins, on: Self.saturday)
    guard case .collects(_, let collect, _) = pages.last else {
      return XCTFail("the last page is not the collects")
    }
    XCTAssertEqual(collect, saturday.collect.text)
  }

  func testPortionSlicesVersesByNumber() {
    let psalm = sequence(Self.book()).psalm(for: PsalmPortion(psalm: 119, from: 3, to: 5))
    XCTAssertEqual(psalm?.verses, ["verse 3", "verse 4", "verse 5"])
    XCTAssertNil(sequence(Self.book()).psalm(for: PsalmPortion(psalm: 119, from: 9, to: 12)))
  }

  func testTheTriduumOmitsTheGloriaEverywhereAndTheAntiphon() {
    var ordinary = Dictionary(uniqueKeysWithValues: Self.requiredIDs.map { ($0, Self.text($0)) })
    ordinary["ep-responsory"] = OrdinaryText(
      title: "ep-responsory", subtitle: "", rubric: "",
      lines: [
        .init(speaker: "Officiant", text: "O God, make speed to save us."),
        .init(speaker: "All", text: "Glory be to the Father", gloria: true),
      ], pointed: false)
    var ep = DailyOfficeDay.Office(
      psalms: [PsalmPortion(psalm: 4, from: nil, to: nil)], lessons: ["Is 2:1-5", "Rv 1"],
      invitatory: nil, canticles: ["magnificat", "nunc-dimittis"], collectDate: nil,
      antiphon: nil, phosHilaron: false)
    ep.gloriaPatri = "omitted"
    let pages = sequence(Self.book(ordinary: ordinary, ep: ep))
      .pages(for: .evensong, on: Self.saturday)

    guard pages.count > 2, case .ordinary(_, let opening) = pages[1],
      case .psalm(_, _, _, let gloria) = pages[2]
    else { return XCTFail("unexpected page order") }
    XCTAssertEqual(opening.first?.lines.map(\.text), ["O God, make speed to save us."])
    XCTAssertEqual(gloria, "")
    // With no antiphon the office ends on the collects.
    guard case .collects = pages.last else { return XCTFail("the last page is not the collects") }
  }

  func testPassiontideKeepsThePsalmGloria() {
    var ep = DailyOfficeDay.Office(
      psalms: [PsalmPortion(psalm: 4, from: nil, to: nil)], lessons: ["Is 2:1-5", "Rv 1"],
      invitatory: nil, canticles: ["magnificat", "nunc-dimittis"], collectDate: nil,
      antiphon: "ave-regina", phosHilaron: false)
    ep.gloriaPatri = "omittedFromResponsories"
    let pages = sequence(Self.book(ep: ep)).pages(for: .evensong, on: Self.saturday)
    guard pages.count > 2, case .psalm(_, _, _, let gloria) = pages[2] else {
      return XCTFail("page 3 is not a psalm")
    }
    XCTAssertEqual(gloria, "Glory be")
  }

  // MARK: - Complete or nothing

  func testAMissingFixedTextWithholdsTheOfficeRatherThanShowingPartOfIt() {
    var ordinary = Dictionary(uniqueKeysWithValues: Self.requiredIDs.map { ($0, Self.text($0)) })
    ordinary["nunc-dimittis"] = nil
    let book = Self.book(ordinary: ordinary)
    XCTAssertTrue(sequence(book).pages(for: .evensong, on: Self.saturday).isEmpty)
    XCTAssertFalse(sequence(book).pages(for: .matins, on: Self.saturday).isEmpty)
  }

  func testADayOutsideTheEditionHasNoPages() {
    XCTAssertTrue(
      sequence(Self.book()).pages(for: .matins, on: Self.date(2028, 1, 1)).isEmpty)
  }

  func testACorruptBundleDecodesEmpty() {
    XCTAssertEqual(DailyOfficeBook.decode(from: Data("{}".utf8)), .empty)
  }

  // MARK: - Reader chrome

  func testOnlyTheLastPageSaysAmen() {
    let pages = sequence(Self.book()).pages(for: .evensong, on: Self.saturday)
    let chrome = pages.indices.map {
      DailyOfficeReaderModel.describe(pages[$0], at: $0, of: pages.count, office: .evensong)
    }
    XCTAssertEqual(chrome.filter(\.isFinal).count, 1)
    XCTAssertTrue(chrome.last!.isFinal)
    XCTAssertEqual(chrome.first?.headerLeading, "Evensong")
  }

  func testEveryPageButTheFirstCanGoBack() {
    let pages = sequence(Self.book()).pages(for: .evensong, on: Self.saturday)
    let chrome = pages.indices.map {
      DailyOfficeReaderModel.describe(pages[$0], at: $0, of: pages.count, office: .evensong)
    }
    XCTAssertGreaterThan(chrome.count, 2)
    XCTAssertFalse(chrome.first!.canGoBack)
    XCTAssertEqual(chrome.dropFirst().filter { !$0.canGoBack }.count, 0)
    // Including the Amen page.
    XCTAssertTrue(chrome.last!.canGoBack)
  }

  func testVerseNumbersAreFoundButWordsAreNot() {
    // Rendering is a Text; assert the parse it relies on instead.
    let matches = "1 O LORD, sure. 2 For thou hast. 7–8 Therefore".matches(
      of: /(^|\s)(\d{1,3}(?:–\d{1,3})?)\s(?=\D)/)
    XCTAssertEqual(matches.map { String($0.2) }, ["1", "2", "7–8"])
  }
}
