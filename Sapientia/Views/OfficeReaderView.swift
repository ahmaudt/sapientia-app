import SwiftUI

/// The office itself — screens 26–28 and 30.
///
/// The reader owns its chrome rather than using `BlueprintStage`: the utility
/// stages centre a title between a Cancel and a Done, while the office's header
/// is the hour in rubric and the day, with nothing between them. It is set on
/// the reading ground, like the St. Bede reader, not on the dark rite.
struct OfficeReaderView: View {
  let hour: LittleHour
  /// The day the office is being prayed for. Recorded against this, never
  /// against `Date()` at Amen time.
  var day: Date = Date()

  var sequence: OfficeSequence = OfficeSequence()
  var completion: OfficeCompletion = OfficeCompletion()
  var liturgy: OrdinariateCalendar = OrdinariateCalendar()
  var calendar: Calendar = .current

  @Environment(\.dismiss) private var dismiss
  @State private var pageIndex = 0

  private var pages: [OfficePage] {
    sequence.pages(for: hour, on: day)
  }

  private var current: OfficeReaderPage? {
    guard pageIndex < pages.count else { return nil }
    return OfficeReaderModel.describe(
      pages[pageIndex], at: pageIndex, of: pages.count,
      hour: hour, on: day, calendar: calendar, liturgy: liturgy)
  }

  var body: some View {
    ZStack {
      SapientiaTheme.background.ignoresSafeArea()

      if let current, pageIndex < pages.count {
        VStack(spacing: 0) {
          header(current)

          ScrollView(showsIndicators: false) {
            OfficePageView(page: pages[pageIndex])
              .padding(.horizontal, SapientiaTheme.space8)
              .padding(.top, SapientiaTheme.space6)
              .padding(.bottom, SapientiaTheme.space8)
              .frame(maxWidth: .infinity, alignment: .leading)
          }
          // A new page starts at its beginning, not where the last one was
          // scrolled to.
          .id(pageIndex)

          footer(current)
        }
      } else {
        // The bundle failed to load. Say so plainly rather than showing an
        // empty steel field with no way out.
        unavailable
      }
    }
  }

  // MARK: - Chrome

  private func header(_ page: OfficeReaderPage) -> some View {
    OfficeReaderHeader(leading: page.headerLeading, trailing: page.headerTrailing) {
      dismiss()
    }
  }

  private func footer(_ page: OfficeReaderPage) -> some View {
    OfficeReaderFooter(page: page, onBack: goBack, onAdvance: advance, onFinish: finish)
  }

  private var unavailable: some View {
    OfficeUnavailableView(
      title: "The office is unavailable.",
      detail: "Its texts could not be read from the app bundle."
    ) { dismiss() }
  }

  // MARK: - Actions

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
    completion.amen(hour, on: day, at: Date())
    dismiss()
  }
}

#Preview {
  OfficeReaderView(hour: .terce)
}
