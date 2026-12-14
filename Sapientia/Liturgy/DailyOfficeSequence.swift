import Foundation

// Composing Morning or Evening Prayer into the pages the reader turns.
//
// Pure and synchronous, like `OfficeSequence` for the Little Hours: every
// choice that varies by day (the psalms, the lessons, the canticles, whose
// Collect, which Marian antiphon) was made by the build pipeline and arrives
// in the bundle, so this type only puts the day's parts in the order of the
// rite. A day the bundle cannot complete yields no pages at all, never a
// partial office.

/// One screen of Morning or Evening Prayer.
enum DailyOfficePage: Equatable {
  /// One or more fixed texts said straight on from each other.
  case ordinary(heading: String, texts: [OrdinaryText])
  /// `index` is 1-based for display ("Psalm 2 of 3").
  case psalm(Psalm, index: Int, of: Int, gloria: String)
  case lesson(ordinal: String, passage: Passage, announce: String?, ending: OrdinaryText?)
  /// The Collect of the Day, then the office's fixed collects and the Grace.
  case collects(dayName: String, collectOfTheDay: String, texts: [OrdinaryText])
}

struct DailyOfficeSequence {
  let book: DailyOfficeBook
  /// The pointed Gloria said after each psalm: the same text the Little Hours
  /// use, so it is read from that bundle rather than duplicated.
  let gloria: String
  let calendar: Calendar
  let liturgy: OrdinariateCalendar

  init(
    book: DailyOfficeBook = .bundled,
    gloria: String = LittleHoursDataset.loadBundled().gloria,
    calendar: Calendar = .current,
    liturgy: OrdinariateCalendar = OrdinariateCalendar()
  ) {
    self.book = book
    self.gloria = gloria
    self.calendar = calendar
    self.liturgy = liturgy
  }

  /// "2026-12-13" in the reader's calendar: the key the bundle uses.
  func key(for date: Date) -> String {
    let parts = calendar.dateComponents([.year, .month, .day], from: date)
    return String(format: "%04d-%02d-%02d", parts.year ?? 0, parts.month ?? 0, parts.day ?? 0)
  }

  /// The day's entry, or nil when the date is outside this edition.
  func entry(on date: Date) -> DailyOfficeDay? {
    book.day(key(for: date))
  }

  /// The ordered pages, or an empty array when anything the office needs is
  /// missing from the bundle.
  func pages(for office: DailyOffice, on date: Date) -> [DailyOfficePage] {
    guard let day = entry(on: date) else { return [] }
    switch office {
    case .matins: return morning(day.mp, on: date) ?? []
    case .evensong: return evening(day.ep, on: date) ?? []
    case .compline: return []
    }
  }

  // MARK: - The two offices

  private func morning(_ office: DailyOfficeDay.Office, on date: Date) -> [DailyOfficePage]? {
    guard
      let invitatoryID = office.invitatory,
      office.canticles.count == 2,
      office.lessons.count == 2,
      let preparation = texts("confession-bidding", "general-confession", "absolution"),
      let responsory = texts(office.responsory ?? "mp-responsory"),
      let invitatory = texts(invitatoryID),
      let firstCanticle = texts(office.canticles[0]),
      let secondCanticle = texts(office.canticles[1]),
      let prayers = texts("apostles-creed", "lesser-litany", "lords-prayer", "mp-suffrages"),
      let closing = texts("collect-peace-mp", "collect-grace", office.grace ?? "grace"),
      let psalms = psalmPages(office.psalms, gloria: office.gloriaPatri),
      let first = lessonPage("The First Lesson", office.lessons[0]),
      let second = lessonPage("The Second Lesson", office.lessons[1])
    else { return nil }

    let gloria = office.gloriaPatri
    let opening = said(responsory, gloria, responsory: true) + said(invitatory, gloria)
    let collectDay = liturgy.day(for: date)
    return [.ordinary(heading: "The Preparation", texts: preparation)]
      + [.ordinary(heading: "The Responsory", texts: opening)]
      + psalms
      + [first, .ordinary(heading: heading(firstCanticle), texts: firstCanticle)]
      + [second, .ordinary(heading: heading(secondCanticle), texts: secondCanticle)]
      + [.ordinary(heading: "The Creed and the Prayers", texts: prayers)]
      + [
        .collects(
          dayName: collectDay.dayName, collectOfTheDay: collectDay.collect.text,
          texts: closing)
      ]
  }

  private func evening(_ office: DailyOfficeDay.Office, on date: Date) -> [DailyOfficePage]? {
    var hymnIDs: [String] = []
    if office.phosHilaron == true { hymnIDs.append("phos-hilaron") }

    guard
      office.canticles.count == 2,
      office.lessons.count == 2,
      let preparation = texts("confession-bidding", "general-confession", "absolution"),
      let responsory = texts(office.responsory ?? "ep-responsory"),
      let hymn = texts(hymnIDs),
      let firstCanticle = texts(office.canticles[0]),
      let secondCanticle = texts(office.canticles[1]),
      let prayers = texts("apostles-creed", "lesser-litany", "lords-prayer", "ep-suffrages"),
      let closing = texts("collect-peace-ep", "collect-aid", office.grace ?? "grace"),
      let antiphon = texts(office.antiphon.map { [$0] } ?? []),
      let psalms = psalmPages(office.psalms, gloria: office.gloriaPatri),
      let first = lessonPage("The First Lesson", office.lessons[0]),
      let second = lessonPage("The Second Lesson", office.lessons[1])
    else { return nil }

    let gloria = office.gloriaPatri
    let opening = said(responsory, gloria, responsory: true) + said(hymn, gloria)
    // At First Evensong the next day's Collect is said.
    let collectDay = liturgy.day(for: collectDate(office.collectDate) ?? date)
    return [.ordinary(heading: "The Preparation", texts: preparation)]
      + [.ordinary(heading: "The Responsory", texts: opening)]
      + psalms
      + [first, .ordinary(heading: heading(firstCanticle), texts: firstCanticle)]
      + [second, .ordinary(heading: heading(secondCanticle), texts: secondCanticle)]
      + [.ordinary(heading: "The Creed and the Prayers", texts: prayers)]
      + [
        .collects(
          dayName: collectDay.dayName, collectOfTheDay: collectDay.collect.text,
          texts: closing)
      ]
      // No Marian antiphon from Maundy Thursday to Holy Saturday.
      + (antiphon.isEmpty ? [] : [.ordinary(heading: "The Antiphon", texts: antiphon)])
  }

  // MARK: - Parts

  private func texts(_ ids: String...) -> [OrdinaryText]? { texts(ids) }

  /// Every id must resolve; one missing text withholds the whole office.
  private func texts(_ ids: [String]) -> [OrdinaryText]? {
    let found = ids.compactMap { book.ordinary[$0] }
    return found.count == ids.count ? found : nil
  }

  private func heading(_ texts: [OrdinaryText]) -> String {
    texts.first?.title.trimmingCharacters(in: CharacterSet(charactersIn: ". ")) ?? ""
  }

  private func psalmPages(_ portions: [PsalmPortion], gloria rule: String?) -> [DailyOfficePage]? {
    guard !portions.isEmpty else { return nil }
    // In the Triduum the psalms end without the Gloria.
    let closing = rule == "omitted" ? "" : gloria
    var pages: [DailyOfficePage] = []
    for (offset, portion) in portions.enumerated() {
      guard let psalm = psalm(for: portion) else { return nil }
      pages.append(.psalm(psalm, index: offset + 1, of: portions.count, gloria: closing))
    }
    return pages
  }

  /// The texts as said under the day's Gloria rule: left out of the
  /// responsories from Passion Sunday, and out of everything in the Triduum.
  private func said(_ texts: [OrdinaryText], _ rule: String?, responsory: Bool = false)
    -> [OrdinaryText]
  {
    let omit = rule == "omitted" || (rule == "omittedFromResponsories" && responsory)
    guard omit else { return texts }
    return texts.map { text in
      OrdinaryText(
        title: text.title, subtitle: text.subtitle, rubric: text.rubric,
        lines: text.lines.filter { $0.gloria != true }, pointed: text.pointed)
    }
  }

  /// The appointed psalm or portion, verses sliced by their 1-based numbers.
  func psalm(for portion: PsalmPortion) -> Psalm? {
    guard let source = book.psalter[String(portion.psalm)], !source.verses.isEmpty else {
      return nil
    }
    let first = portion.from ?? 1
    let last = portion.to ?? source.verses.count
    guard first >= 1, last <= source.verses.count, first <= last else { return nil }

    let number =
      portion.from == nil && portion.to == nil
      ? "Psalm \(portion.psalm)"
      : "Psalm \(portion.psalm):\(first)–\(last)"
    return Psalm(
      number: number, latin: source.latin,
      verses: Array(source.verses[(first - 1)...(last - 1)]))
  }

  private func lessonPage(_ ordinal: String, _ citation: String) -> DailyOfficePage? {
    guard let passage = book.passages[citation], !passage.paragraphs.isEmpty else { return nil }
    let announce: String? = {
      guard
        let template = book.ordinary["lesson-announce"]?.lines.first?.text,
        let bookName = passage.book
      else { return nil }
      return template.replacingOccurrences(of: "{book}", with: bookName)
    }()
    return .lesson(
      ordinal: ordinal, passage: passage, announce: announce,
      ending: book.ordinary["lesson-ending"])
  }

  private func collectDate(_ key: String?) -> Date? {
    guard let key else { return nil }
    let parts = key.split(separator: "-").compactMap { Int($0) }
    guard parts.count == 3 else { return nil }
    return calendar.date(from: DateComponents(year: parts[0], month: parts[1], day: parts[2]))
  }
}
