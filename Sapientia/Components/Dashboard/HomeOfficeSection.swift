import SwiftUI

// Home's "The Daily Office" section under the feast card: the day's three
// Little Hours, joined by Morning and Evening Prayer when they have reminders
// set, in clock order, with the office owed now made actionable in one tap.

/// A Morning or Evening Prayer row on Home.
///
/// Carries no kept state: those offices are not recorded in `KeptHoursStore`
/// (see `DailyOffice`), so Home can only say when each is set for.
struct DailyOfficeHomeRow: Equatable {
  let office: DailyOffice
  /// "Morning Prayer — Matins", as The Hours lists it.
  let title: String
  /// "8:45" — the reminder's time.
  let timeLabel: String
}

enum HomeOfficeRow: Equatable {
  case littleHour(LittleHourRow)
  case dailyOffice(DailyOfficeHomeRow)
}

enum HomeOfficeSectionModel {

  /// Every Little Hour, plus each office from `remindableOffices` whose
  /// reminder is on, ordered by time.
  ///
  /// The Little Hours rows come from `LittleHoursRowModel` rather than being
  /// derived again, so Home and The Hours screen can never disagree about
  /// which hour is due.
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

    let dailyOffices = remindedOffices.map { office in
      let minutes = DailyOfficeSettings.minutes(for: office)
      return (
        minutes: minutes,
        row: HomeOfficeRow.dailyOffice(
          DailyOfficeHomeRow(
            office: office,
            title: "\(DailyOfficeReaderModel.name(office)) — \(office.displayName)",
            timeLabel: LittleHoursRowModel.timeLabel(minutes)))
      )
    }

    // Offset breaks ties, so an office set to the same minute as a Little Hour
    // keeps a stable place ahead of it.
    return (dailyOffices + littleHours).enumerated()
      .sorted { ($0.element.minutes, $0.offset) < ($1.element.minutes, $1.offset) }
      .map(\.element.row)
  }

  /// The line beneath the section header: how the Little Hours stand, and
  /// what is owed or due next.
  static func summary(
    on day: Date,
    now: Date,
    store: KeptHoursStore,
    calendar: Calendar = .current
  ) -> String {
    let enabled = LittleHoursRowModel.rows(on: day, now: now, store: store, calendar: calendar)
      .filter { $0.state != .disabled }
    let offices = remindedOffices
    guard !enabled.isEmpty || !offices.isEmpty else { return "No hours are set." }

    let next = nextClause(
      littleHours: enabled, offices: offices,
      minutesNow: LittleHoursRowModel.minutesSinceMidnight(now, calendar: calendar))

    // Kept is tracked for the Little Hours alone, so with none of them on
    // there is no progress to report.
    guard !enabled.isEmpty else { return next ?? "Nothing more is due today." }

    let kept = enabled.filter { $0.state == .kept }

    if kept.count == enabled.count {
      let complete: String
      switch enabled.count {
      case 1: complete = "The hour is kept"
      case 2: complete = "Both hours kept"
      default: complete = "All \(spelled(enabled.count)) hours kept"
      }
      return next.map { "\(complete) · \($0)" } ?? "\(complete)."
    }

    let progress =
      kept.isEmpty
      ? "None kept yet"
      : "\(spelled(kept.count, capitalized: true)) of \(spelled(enabled.count)) kept"
    return next.map { "\(progress) · \($0)" } ?? progress
  }

  /// Morning and Evening Prayer, where their reminder is on. Compline is
  /// excluded by `remindableOffices`: it has no reader to open.
  private static var remindedOffices: [DailyOffice] {
    PrayerRemindersModel.remindableOffices.filter(DailyOfficeSettings.isEnabled)
  }

  /// "Sext now" for the Little Hour owed now; otherwise the earliest office
  /// still to come, "Terce at 9:00". Nil when nothing remains.
  private static func nextClause(
    littleHours: [LittleHourRow],
    offices: [DailyOffice],
    minutesNow: Int
  ) -> String? {
    if let current = littleHours.first(where: { $0.state == .current }) {
      return "\(shortName(current.title)) now"
    }

    let upcomingHours = littleHours.filter { $0.state == .upcoming }.map {
      (minutes: LittleHoursSettings.minutes(for: $0.hour), name: shortName($0.title))
    }
    // Not kept, so an office is "to come" only until its time passes.
    let upcomingOffices = offices.map {
      (minutes: DailyOfficeSettings.minutes(for: $0), name: $0.displayName)
    }.filter { $0.minutes > minutesNow }

    guard let next = (upcomingOffices + upcomingHours).min(by: { $0.minutes < $1.minutes }) else {
      return nil
    }
    return "\(next.name) at \(LittleHoursRowModel.timeLabel(next.minutes))"
  }

  /// "Midmorning — Terce" → "Terce".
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
          switch row {
          case .littleHour(let hour):
            compactRow(title: hour.title, isDimmed: hour.state == .disabled) {
              onPrayHour(hour.hour)
            } trailing: {
              trailing(hour)
            }
          case .dailyOffice(let office):
            compactRow(title: office.title, isDimmed: false) {
              onPrayOffice(office.office)
            } trailing: {
              Text(office.timeLabel)
                .font(.sapientiaBody(15))
                .foregroundColor(SapientiaTheme.text.opacity(0.45))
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

  private func compactRow(
    title: String,
    isDimmed: Bool,
    action: @escaping () -> Void,
    @ViewBuilder trailing: () -> some View
  ) -> some View {
    Button(action: action) {
      HStack(alignment: .center, spacing: SapientiaTheme.space3) {
        Text(title)
          .font(.sapientiaBody(17))
          .foregroundColor(isDimmed ? SapientiaTheme.text.opacity(0.45) : SapientiaTheme.text)
        Spacer(minLength: SapientiaTheme.space3)
        trailing()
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
  private func trailing(_ row: LittleHourRow) -> some View {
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

extension HomeOfficeRow {
  /// Stable across refreshes; the raw values of the two enums never collide.
  var id: String {
    switch self {
    case .littleHour(let row): return row.hour.rawValue
    case .dailyOffice(let row): return row.office.rawValue
    }
  }
}
