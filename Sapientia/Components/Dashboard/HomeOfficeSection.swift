import SwiftUI

// Home's "The Daily Office" section under the feast card: the day's three
// Little Hours, joined by Morning and Evening Prayer when they have reminders
// set, in clock order, with the office owed now made actionable in one tap.

enum HomeOfficeRow: Equatable {
  case littleHour(LittleHourRow)
  case dailyOffice(DailyOfficeRow)

  var title: String {
    switch self {
    case .littleHour(let row): return row.title
    case .dailyOffice(let row): return row.title
    }
  }

  var state: LittleHourState {
    switch self {
    case .littleHour(let row): return row.state
    case .dailyOffice(let row): return row.state
    }
  }

  var trailingLabel: String {
    switch self {
    case .littleHour(let row): return row.trailingLabel
    case .dailyOffice(let row): return row.trailingLabel
    }
  }

  /// Stable across refreshes; the raw values of the two enums never collide.
  var id: String {
    switch self {
    case .littleHour(let row): return row.hour.rawValue
    case .dailyOffice(let row): return row.office.rawValue
    }
  }
}

enum HomeOfficeSectionModel {

  /// Every Little Hour, plus Morning and Evening Prayer where their reminder
  /// is on, ordered by time.
  ///
  /// Both kinds of row come from the models The Hours screen uses
  /// (`LittleHoursRowModel`, `DailyOfficeRowModel`) rather than being derived
  /// again, so the two screens can never disagree about which office is due.
  static func rows(
    on day: Date,
    now: Date,
    store: KeptHoursStore,
    calendar: Calendar = .current
  ) -> [HomeOfficeRow] {
    let littleHours = LittleHoursRowModel.rows(
      on: day, now: now, store: store, calendar: calendar
    ).map {
      (minutes: LittleHoursSettings.minutes(for: $0.hour), row: HomeOfficeRow.littleHour($0))
    }

    let dailyOffices = DailyOfficeRowModel.rows(
      on: day, now: now, store: store, calendar: calendar
    )
    .filter { DailyOfficeSettings.isEnabled($0.office) }
    .map {
      (minutes: DailyOfficeSettings.minutes(for: $0.office), row: HomeOfficeRow.dailyOffice($0))
    }

    // Offset breaks ties, so an office set to the same minute as a Little Hour
    // keeps a stable place ahead of it.
    return (dailyOffices + littleHours).enumerated()
      .sorted { ($0.element.minutes, $0.offset) < ($1.element.minutes, $1.offset) }
      .map(\.element.row)
  }

  /// The line beneath the section header: how the day stands, and what is
  /// owed next.
  static func summary(
    on day: Date,
    now: Date,
    store: KeptHoursStore,
    calendar: Calendar = .current
  ) -> String {
    let enabled = rows(on: day, now: now, store: store, calendar: calendar)
      .filter { $0.state != .disabled }
    guard !enabled.isEmpty else { return "No hours are set." }

    let kept = enabled.filter { $0.state == .kept }

    if kept.count == enabled.count {
      switch enabled.count {
      case 1: return "The hour is kept."
      case 2: return "Both hours kept."
      default: return "All \(spelled(enabled.count)) hours kept."
      }
    }

    let progress =
      kept.isEmpty
      ? "None kept yet"
      : "\(spelled(kept.count, capitalized: true)) of \(spelled(enabled.count)) kept"

    // The office owed now, else the next one to come; rows are in clock order.
    if let current = enabled.first(where: { $0.state == .current }) {
      return "\(progress) · \(shortName(current.title)) now"
    }
    if let next = enabled.first(where: { $0.state == .upcoming }) {
      return "\(progress) · \(shortName(next.title)) at \(next.trailingLabel)"
    }
    return progress
  }

  /// "Midmorning — Terce" → "Terce"; "Morning Prayer — Matins" → "Matins".
  private static func shortName(_ title: String) -> String {
    title.components(separatedBy: " — ").last ?? title
  }

  private static func spelled(_ value: Int, capitalized: Bool = false) -> String {
    let formatter = NumberFormatter()
    formatter.numberStyle = .spellOut
    formatter.locale = Locale(identifier: "en_US")
    let words = formatter.string(from: NSNumber(value: value)) ?? String(value)
    guard capitalized, let first = words.first else { return words }
    return first.uppercased() + words.dropFirst()
  }
}

struct HomeOfficeSection: View {
  var day: Date = Date()
  var store: KeptHoursStore = KeptHoursStore()
  var calendar: Calendar = .current
  let onOpenHours: () -> Void
  let onPrayHour: (LittleHour) -> Void
  let onPrayOffice: (DailyOffice) -> Void

  var body: some View {
    // Home is the screen most likely to be open when an hour arrives.
    TimelineView(.periodic(from: .now, by: 60)) { context in
      let rows = HomeOfficeSectionModel.rows(
        on: day, now: context.date, store: store, calendar: calendar)

      VStack(alignment: .leading, spacing: 0) {
        header

        Text(
          HomeOfficeSectionModel.summary(
            on: day, now: context.date, store: store, calendar: calendar)
        )
        .font(.sapientiaBody(13))
        .foregroundColor(SapientiaTheme.muted)
        .padding(.top, SapientiaTheme.space3)

        ForEach(rows, id: \.id) { row in
          compactRow(row) {
            switch row {
            case .littleHour(let hour): onPrayHour(hour.hour)
            case .dailyOffice(let office): onPrayOffice(office.office)
            }
          }
        }
      }
    }
  }

  private var header: some View {
    HStack(alignment: .firstTextBaseline) {
      Text("The Daily Office")
        .sapientiaKicker()
        .textCase(.uppercase)
      Spacer()
      Button(action: onOpenHours) {
        Text("All hours")
          .font(.sapientiaBody(15))
          .foregroundColor(SapientiaTheme.accent700)
      }
      .buttonStyle(.plain)
    }
    .padding(.bottom, SapientiaTheme.space3)
    .overlay(alignment: .bottom) {
      Rectangle().fill(SapientiaTheme.divider).frame(height: 1)
    }
  }

  private func compactRow(_ row: HomeOfficeRow, action: @escaping () -> Void) -> some View {
    Button(action: action) {
      HStack(alignment: .center, spacing: SapientiaTheme.space3) {
        Text(row.title)
          .font(.sapientiaBody(17))
          .foregroundColor(
            row.state == .disabled ? SapientiaTheme.text.opacity(0.45) : SapientiaTheme.text)
        Spacer(minLength: SapientiaTheme.space3)
        trailing(row)
      }
      .padding(.vertical, SapientiaTheme.space3)
      .contentShape(Rectangle())
    }
    .buttonStyle(.plain)
    .overlay(alignment: .bottom) {
      Rectangle().fill(SapientiaTheme.divider).frame(height: 1)
    }
  }

  @ViewBuilder
  private func trailing(_ row: HomeOfficeRow) -> some View {
    switch row.state {
    case .kept:
      Text(row.trailingLabel)
        .font(.sapientiaBody(11))
        .foregroundColor(SapientiaTheme.accent800)
        .padding(.horizontal, 10)
        .padding(.vertical, 3)
        .background(SapientiaTheme.accent100)
    case .current:
      Text("Pray")
        .font(.sapientiaBody(15))
        .foregroundColor(SapientiaTheme.paper)
        .padding(.vertical, 5)
        .padding(.horizontal, SapientiaTheme.space4)
        .background(SapientiaTheme.accent)
        .clipShape(RoundedRectangle(cornerRadius: 4, style: .continuous))
    case .upcoming:
      Text(row.trailingLabel)
        .font(.sapientiaBody(15))
        .foregroundColor(SapientiaTheme.text.opacity(0.45))
    case .disabled:
      Text(row.trailingLabel)
        .font(.sapientiaBody(15))
        .foregroundColor(SapientiaTheme.text.opacity(0.28))
    }
  }
}
