import Foundation

// Row state for Morning and Evening Prayer, shared by The Hours screen and
// Home, by the same rules `LittleHoursRowModel` applies to the Little Hours.

struct DailyOfficeRow: Equatable {
  let office: DailyOffice
  /// "Morning Prayer — Matins", as the reader names it.
  let title: String
  /// What the office holds.
  let caption: String
  /// Kept, owed now, still to come, or reminder off — as for a Little Hour.
  let state: LittleHourState
  /// "Prayed 8:51" when kept, otherwise the reminder's time.
  let trailingLabel: String
}

enum DailyOfficeRowModel {

  /// The offices the reader carries. Compline is scheduled but has no reader,
  /// so it has no row to open.
  static let offices: [DailyOffice] = PrayerRemindersModel.remindableOffices

  /// Both rows in clock order, for a day as at a moment.
  static func rows(
    on day: Date,
    now: Date,
    store: KeptHoursStore,
    calendar: Calendar = .current
  ) -> [DailyOfficeRow] {
    let ordered = offices.enumerated()
      .sorted {
        (DailyOfficeSettings.minutes(for: $0.element), $0.offset)
          < (DailyOfficeSettings.minutes(for: $1.element), $1.offset)
      }
      .map(\.element)

    let current = currentOffice(on: day, now: now, store: store, calendar: calendar)

    return ordered.map { office in
      let time = LittleHoursRowModel.timeLabel(DailyOfficeSettings.minutes(for: office))
      let kept = store.wasKept(office, on: day)

      let state: LittleHourState
      if kept {
        state = .kept
      } else if !DailyOfficeSettings.isEnabled(office) {
        state = .disabled
      } else if office == current {
        state = .current
      } else {
        state = .upcoming
      }

      return DailyOfficeRow(
        office: office,
        title: "\(DailyOfficeReaderModel.name(office)) — \(office.displayName)",
        caption: caption(office),
        state: state,
        trailingLabel: kept
          ? "Prayed \(store.keptTimeLabel(office, on: day) ?? time)"
          : time)
    }
  }

  /// The **earliest** office with its reminder on, not yet kept, whose time
  /// has arrived — the rule `LittleHoursRowModel.currentHour` applies.
  ///
  /// Judged among these offices alone, so an unprayed Morning Prayer (said at
  /// the parish, perhaps) never stands in the way of the Little Hour owed.
  static func currentOffice(
    on day: Date,
    now: Date,
    store: KeptHoursStore,
    calendar: Calendar = .current
  ) -> DailyOffice? {
    guard calendar.isDate(day, inSameDayAs: now) else { return nil }
    let minutesNow = LittleHoursRowModel.minutesSinceMidnight(now, calendar: calendar)

    return
      offices
      .filter { DailyOfficeSettings.isEnabled($0) && !store.wasKept($0, on: day) }
      .filter { DailyOfficeSettings.minutes(for: $0) <= minutesNow }
      .min { DailyOfficeSettings.minutes(for: $0) < DailyOfficeSettings.minutes(for: $1) }
  }

  private static func caption(_ office: DailyOffice) -> String {
    switch office {
    case .matins:
      return "The psalms and lessons of the day, the Te Deum or its canticle, the Benedictus."
    case .evensong:
      return "The psalms and lessons of the day, the Magnificat and the Nunc dimittis."
    case .compline: return ""
    }
  }
}
