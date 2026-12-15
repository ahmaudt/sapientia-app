import Foundation

// The three offices Sapientia announces: Matins, Evensong and Compline.
//
// Morning and Evening Prayer also have a reader (`DailyOfficeReaderView`);
// Compline is announced only, to be prayed from a physical copy of Divine
// Worship: Daily Office.
//
// Deliberately separate from `LittleHour`, whose cases drive the Little Hours'
// reader, dataset and reminders. Morning and Evening Prayer are kept in the
// same `KeptHoursStore` and week grid through their own overloads; adding
// cases to `LittleHour` would have dragged Compline, which has no reader, in.

/// One of the three offices announced by notice alone.
///
/// Raw values match both the notification identifier suffix
/// (`daily-2026-09-04-evensong`) and the `UserDefaults` storage keys, so the
/// spelling is fixed in one place.
enum DailyOffice: String, CaseIterable, Hashable {
  case matins
  case evensong
  case compline

  /// "Matins", "Evensong", "Compline" - the notice title and the settings row.
  ///
  /// Written out rather than derived from `rawValue.capitalized`, for two
  /// reasons: `capitalized` is locale-driven, and the "Matins" spelling is a
  /// decision worth pinning where it can be read. One `t` - the app tracks
  /// Divine Worship: Daily Office, North American Edition, which spells it
  /// "Morning Prayer (Matins)". "Mattins" is the Commonwealth Edition.
  ///
  /// Deliberately not the Little Hours' two-part `displayTitle` form
  /// ("Midmorning - Terce"): those offices carry an English name and a Latin
  /// one and the screens show both, while these have a single name apiece.
  var displayName: String {
    switch self {
    case .matins: return "Matins"
    case .evensong: return "Evensong"
    case .compline: return "Compline"
    }
  }
}
