import SwiftUI

/// Screen 25 — the day's offices, with the week's observance beneath.
struct TheHoursView: View {
  var day: Date = Date()
  var store: KeptHoursStore = KeptHoursStore()
  var calendar: Calendar = .current
  var liturgy: OrdinariateCalendar = OrdinariateCalendar()

  @Environment(\.dismiss) private var dismiss
  @State private var hourToPray: LittleHour?
  @State private var officeToPray: DailyOffice?
  @State private var showReminders = false
  /// Bumped after an Amen so the rows and grid re-read the store.
  @State private var refreshToken = 0

  var body: some View {
    BlueprintStage(
      title: "The Hours",
      leadingLabel: "Home",
      leadingAction: { dismiss() },
      trailingLabel: "Remind",
      trailingAction: { showReminders = true }
    ) {
      // A minute is fine-grained enough for hours that turn over on the hour,
      // and keeps the screen live if it is left open as one arrives.
      TimelineView(.periodic(from: .now, by: 60)) { context in
        content(now: context.date)
      }
      .id(refreshToken)
    }
    .fullScreenCover(item: $hourToPray) { hour in
      OfficeReaderView(
        hour: hour,
        day: day,
        completion: OfficeCompletion(store: store),
        liturgy: liturgy,
        calendar: calendar
      )
      .onDisappear { refreshToken += 1 }
    }
    .fullScreenCover(item: $officeToPray) { office in
      DailyOfficeReaderView(
        office: office, day: day,
        sequence: DailyOfficeSequence(calendar: calendar, liturgy: liturgy),
        completion: OfficeCompletion(store: store)
      )
      .onDisappear { refreshToken += 1 }
    }
    .fullScreenCover(isPresented: $showReminders) {
      PrayerRemindersView()
        .onDisappear { refreshToken += 1 }
    }
  }

  private func content(now: Date) -> some View {
    VStack(alignment: .leading, spacing: SapientiaTheme.space6) {
      header

      VStack(alignment: .leading, spacing: 0) {
        SectionHeaderLabel(title: "Morning and Evening Prayer")
        ForEach(
          DailyOfficeRowModel.rows(on: day, now: now, store: store, calendar: calendar),
          id: \.office
        ) { row in
          OfficeRowView(
            title: row.title, caption: row.caption, state: row.state,
            trailingLabel: row.trailingLabel
          ) { officeToPray = row.office }
        }
      }

      VStack(alignment: .leading, spacing: 0) {
        SectionHeaderLabel(title: "The Little Hours")
        ForEach(rows(now: now), id: \.hour) { row in
          OfficeRowView(
            title: row.title, caption: row.caption, state: row.state,
            trailingLabel: row.trailingLabel
          ) { hourToPray = row.hour }
        }
      }

      HoursWeekGrid(
        week: KeptHoursAggregator.aggregate(
          weekOf: day, store: store, calendar: calendar))

      Text(
        "The hours are not tied to the clock. A reminder names the hour; the office waits until you come to it."
      )
      .font(.sapientiaBody(13))
      .lineSpacing(3)
      .foregroundColor(SapientiaTheme.muted)
      .fixedSize(horizontal: false, vertical: true)
    }
  }

  private var header: some View {
    VStack(alignment: .leading, spacing: SapientiaTheme.space1) {
      Text(dateHeading)
        .sapientiaKicker(color: SapientiaTheme.rubric)
        .textCase(.uppercase)
      Text(liturgy.day(for: day).dayName)
        .font(.sapientiaHeading(30))
        .foregroundColor(SapientiaTheme.text)
        .fixedSize(horizontal: false, vertical: true)
    }
  }

  private var dateHeading: String {
    let formatter = DateFormatter()
    formatter.calendar = calendar
    formatter.timeZone = calendar.timeZone
    formatter.dateFormat = "EEEE · d MMMM"
    return formatter.string(from: day)
  }

  private func rows(now: Date) -> [LittleHourRow] {
    LittleHoursRowModel.rows(on: day, now: now, store: store, calendar: calendar)
  }
}

// MARK: - One row

/// A Little Hour or Morning or Evening Prayer: the same states, drawn alike.
struct OfficeRowView: View {
  let title: String
  let caption: String
  let state: LittleHourState
  let trailingLabel: String
  let onTap: () -> Void

  var body: some View {
    Button(action: onTap) {
      HStack(alignment: .center, spacing: SapientiaTheme.space4) {
        VStack(alignment: .leading, spacing: 2) {
          Text(title)
            .font(.sapientiaHeading(20))
            .foregroundColor(SapientiaTheme.text)
          Text(caption)
            .font(.sapientiaBody(13))
            .foregroundColor(
              state == .current
                ? SapientiaTheme.accent700
                : SapientiaTheme.muted)
        }
        Spacer(minLength: SapientiaTheme.space3)
        trailing
      }
      .padding(.vertical, SapientiaTheme.space4)
      .padding(.horizontal, state == .current ? SapientiaTheme.space4 : 0)
      .background(state == .current ? SapientiaTheme.accent100 : Color.clear)
      // The current row bleeds to the card edge, as screen 25 draws it.
      .padding(.horizontal, state == .current ? -SapientiaTheme.space4 : 0)
      .contentShape(Rectangle())
    }
    .buttonStyle(.plain)
    .overlay(alignment: .bottom) {
      Rectangle().fill(SapientiaTheme.divider).frame(height: 1)
    }
  }

  @ViewBuilder
  private var trailing: some View {
    switch state {
    case .kept:
      Text(trailingLabel)
        .font(.sapientiaBody(11))
        .foregroundColor(SapientiaTheme.accent800)
        .padding(.horizontal, 10)
        .padding(.vertical, 3)
        .background(SapientiaTheme.accent100)
    case .current:
      Text("Pray")
        .font(.sapientiaBody(15))
        .foregroundColor(SapientiaTheme.paper)
        .padding(.vertical, SapientiaTheme.space2)
        .padding(.horizontal, SapientiaTheme.space4)
        .background(SapientiaTheme.accent)
        .clipShape(RoundedRectangle(cornerRadius: 4, style: .continuous))
    case .upcoming:
      Text(trailingLabel)
        .font(.sapientiaBody(15))
        .foregroundColor(SapientiaTheme.text.opacity(0.45))
    case .disabled:
      Text(trailingLabel)
        .font(.sapientiaBody(15))
        .foregroundColor(SapientiaTheme.text.opacity(0.28))
    }
  }
}

extension DailyOffice: Identifiable {
  var id: String { rawValue }
}

// Lets `LittleHour` drive `.fullScreenCover(item:)`.
extension LittleHour: Identifiable {
  var id: String { rawValue }
}

#Preview {
  TheHoursView()
}
