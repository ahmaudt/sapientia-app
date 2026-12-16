import SwiftUI

/// Morning or Evening Prayer, page by page, in the same chrome as the Little
/// Hours.
///
/// Amen records the office as kept, exactly as the Little Hours' reader does.
struct DailyOfficeReaderView: View {
  let office: DailyOffice
  /// The day the office is being prayed for. Recorded against this, never
  /// against `Date()` at Amen time.
  var day: Date = Date()
  var sequence: DailyOfficeSequence = DailyOfficeSequence()
  var completion: OfficeCompletion = OfficeCompletion()

  @Environment(\.dismiss) private var dismiss
  @State private var pageIndex = 0
  @State private var pages: [DailyOfficePage] = []
  @State private var loaded = false

  var body: some View {
    ZStack {
      SapientiaTheme.background.ignoresSafeArea()

      if !loaded {
        ProgressView().tint(SapientiaTheme.muted)
      } else if pageIndex < pages.count {
        let chrome = DailyOfficeReaderModel.describe(
          pages[pageIndex], at: pageIndex, of: pages.count, office: office)
        VStack(spacing: 0) {
          OfficeReaderHeader(leading: chrome.headerLeading, trailing: chrome.headerTrailing) {
            dismiss()
          }
          ScrollView(showsIndicators: false) {
            DailyOfficePageView(page: pages[pageIndex])
              .padding(.horizontal, SapientiaTheme.space8)
              .padding(.top, SapientiaTheme.space6)
              .padding(.bottom, SapientiaTheme.space8)
              .frame(maxWidth: .infinity, alignment: .leading)
          }
          // A new page starts at its beginning.
          .id(pageIndex)
          OfficeReaderFooter(page: chrome, onBack: goBack, onAdvance: advance, onFinish: finish)
        }
      } else {
        OfficeUnavailableView(
          title: "\(DailyOfficeReaderModel.name(office)) is not in this edition.",
          detail: DailyOfficeReaderModel.unavailableDetail(sequence: sequence, on: day)
        ) { dismiss() }
      }
    }
    .task {
      // The bundle is a few megabytes; read it off the main thread the first
      // time, so the cover appears at once.
      let built = await Task.detached(priority: .userInitiated) { [sequence, office, day] in
        sequence.pages(for: office, on: day)
      }.value
      pages = built
      loaded = true
    }
  }

  private func advance() {
    guard pageIndex < pages.count - 1 else { return }
    withAnimation(.easeInOut(duration: 0.18)) {
      pageIndex += 1
    }
  }

  private func goBack() {
    guard pageIndex > 0 else { return }
    withAnimation(.easeInOut(duration: 0.18)) {
      pageIndex -= 1
    }
  }

  private func finish() {
    completion.amen(office, on: day, at: Date())
    dismiss()
  }
}

enum DailyOfficeReaderModel {
  /// "Morning Prayer", "Evening Prayer" — the names Divine Worship uses.
  static func name(_ office: DailyOffice) -> String {
    switch office {
    case .matins: return "Morning Prayer"
    case .evensong: return "Evening Prayer"
    case .compline: return "Compline"
    }
  }

  static func describe(
    _ page: DailyOfficePage, at index: Int, of total: Int, office: DailyOffice
  ) -> OfficeReaderPage {
    let isFinal = index == total - 1
    let leading = office.displayName
    let progress = "\(index + 1) of \(total)"

    let trailing: String
    var note: String? = progress
    switch page {
    case .ordinary(let heading, let texts):
      trailing = heading
      if texts.contains(where: \.pointed) { note = "\(progress) · the pause is at the asterisk" }
    case .psalm(_, let position, let count, _):
      trailing = "Psalm \(position) of \(count)"
      note = "\(progress) · the pause is at the asterisk"
    case .lesson(let ordinal, _, _, _):
      trailing = ordinal.replacingOccurrences(of: "The ", with: "")
    case .collects:
      trailing = "The Collects"
    }

    return OfficeReaderPage(
      headerLeading: leading,
      headerTrailing: trailing,
      footerNote: isFinal ? nil : note,
      actionLabel: "Continue",
      isFinal: isFinal,
      canGoBack: index > 0)
  }

  static func unavailableDetail(sequence: DailyOfficeSequence, on day: Date) -> String {
    let coverage = sequence.book.coverage
    guard !coverage.first.isEmpty else {
      return "Its texts could not be read from the app bundle."
    }
    return
      "This edition carries the psalms and lessons appointed from \(spoken(coverage.first, sequence)) to \(spoken(coverage.last, sequence)). A later update brings the next year's."
  }

  /// "2026-11-29" as "29 November 2026".
  private static func spoken(_ key: String, _ sequence: DailyOfficeSequence) -> String {
    let parts = key.split(separator: "-").compactMap { Int($0) }
    guard parts.count == 3,
      let date = sequence.calendar.date(
        from: DateComponents(year: parts[0], month: parts[1], day: parts[2], hour: 12))
    else { return key }
    let formatter = DateFormatter()
    formatter.calendar = sequence.calendar
    formatter.timeZone = sequence.calendar.timeZone
    formatter.dateFormat = "d MMMM yyyy"
    return formatter.string(from: date)
  }
}
