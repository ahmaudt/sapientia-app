import Foundation

// The week grid on screen 25: seven columns of a cell per office, and the
// caption beneath it. Pure and synchronous, mirroring `ObservedDaysAggregator`.

/// One cell of the grid.
enum KeptHourCell: Equatable {
  case kept
  case notKept
  /// The hour is switched off, or the day is a quiet Sunday — nothing is owed,
  /// so the cell renders inert rather than as a failure.
  case notRequired
}

struct KeptHoursDay: Equatable {
  let date: Date
  /// One cell per row of `KeptHoursWeek.rowNames`, in that order.
  let cells: [KeptHourCell]
}

struct KeptHoursWeek: Equatable {
  /// Sunday through Saturday, matching the grid's column order.
  let days: [KeptHoursDay]
  /// Hours the user's own rule asks for this week.
  let denominator: Int
  /// Required hours actually kept. Never exceeds `denominator`.
  let keptCount: Int
  /// The grid's rows, top to bottom: "Terce", "Sext", "None", with "Matins"
  /// above and "Evensong" below when they are part of the week.
  let rowNames: [String]

  /// "Twelve of eighteen hours kept so far this week." — spelled out, as the
  /// design writes it.
  var caption: String {
    "\(Self.spelled(keptCount, capitalized: true)) of \(Self.spelled(denominator)) hours kept so far this week."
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

enum KeptHoursAggregator {

  /// Build the week containing `date`.
  ///
  /// The denominator counts the cells actually owed — never a fixed 3 × 6.
  /// With an hour switched off, a hardcoded multiplier would show a target the
  /// user cannot reach; and Morning and Evening Prayer keep their own Sundays.
  static func aggregate(
    weekOf date: Date,
    store: KeptHoursStore,
    calendar: Calendar = .current,
    remindsOnSundays: Bool? = nil,
    isEnabled: ((LittleHour) -> Bool)? = nil,
    officeRemindsOnSundays: Bool? = nil,
    isOfficeEnabled: ((DailyOffice) -> Bool)? = nil
  ) -> KeptHoursWeek {
    let sundaysCount = remindsOnSundays ?? LittleHoursSettings.remindsOnSundays
    let enabled = isEnabled ?? { LittleHoursSettings.isEnabled($0) }
    let officeSundaysCount = officeRemindsOnSundays ?? DailyOfficeSettings.remindsOnSundays
    let officeEnabled = isOfficeEnabled ?? { DailyOfficeSettings.isEnabled($0) }

    let start = startOfWeek(for: date, calendar: calendar)
    let weekDays = (0..<7).compactMap { calendar.date(byAdding: .day, value: $0, to: start) }
    let isSunday = { (day: Date) in calendar.component(.weekday, from: day) == 1 }

    /// One row of the grid: whether its office is owed on a day — a quiet
    /// Sunday or a switched-off reminder owes nothing — and whether it was kept.
    struct Row {
      let name: String
      let isOwed: (Date) -> Bool
      let wasKept: (Date) -> Bool
    }

    let dataset = LittleHoursDataset.loadBundled()
    let littleHours = LittleHour.allCases.map { hour in
      Row(
        name: OfficeReaderModel.hourName(hour, dataset: dataset),
        isOwed: { enabled(hour) && !(isSunday($0) && !sundaysCount) },
        wasKept: { store.wasKept(hour, on: $0) })
    }

    // Morning and Evening Prayer bracket the day. Each joins the grid when its
    // reminder is on, or when it was prayed this week regardless, so a
    // prayed office is never hidden.
    func office(_ office: DailyOffice) -> [Row] {
      guard officeEnabled(office) || weekDays.contains(where: { store.wasKept(office, on: $0) })
      else { return [] }
      return [
        Row(
          name: office.displayName,
          isOwed: { officeEnabled(office) && !(isSunday($0) && !officeSundaysCount) },
          wasKept: { store.wasKept(office, on: $0) })
      ]
    }
    let rows = office(.matins) + littleHours + office(.evensong)

    var denominator = 0
    var keptCount = 0
    let days = weekDays.map { day in
      KeptHoursDay(
        date: day,
        cells: rows.map { row -> KeptHourCell in
          let owed = row.isOwed(day)
          if owed { denominator += 1 }
          if row.wasKept(day) {
            // A prayed hour is shown as prayed even when nothing was owed —
            // the notice is what a quiet Sunday suppresses, not the office.
            if owed { keptCount += 1 }
            return .kept
          }
          return owed ? .notKept : .notRequired
        })
    }

    return KeptHoursWeek(
      days: days, denominator: denominator, keptCount: keptCount, rowNames: rows.map(\.name))
  }

  /// Sunday-based, matching `ObservedDaysAggregator` and the grid's Sun…Sat
  /// columns. Computed from the weekday component rather than relying on the
  /// calendar's `firstWeekday`, which varies by locale.
  static func startOfWeek(for date: Date, calendar: Calendar = .current) -> Date {
    let startOfDay = calendar.startOfDay(for: date)
    let weekday = calendar.component(.weekday, from: startOfDay)
    return calendar.date(byAdding: .day, value: -(weekday - 1), to: startOfDay) ?? startOfDay
  }
}
