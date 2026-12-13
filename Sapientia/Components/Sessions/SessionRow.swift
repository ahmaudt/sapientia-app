import Foundation
import SwiftUI

struct SessionRow: View {
  var session: BlockedProfileSession

  var body: some View {
    VStack(alignment: .leading, spacing: 8) {
      Text(DateFormatters.formatSessionDate(session.startTime))
        .font(.sapientiaBody(17))
        .fontWeight(.semibold)
        .foregroundStyle(SapientiaTheme.muted)

      HStack(alignment: .firstTextBaseline, spacing: 8) {
        Text(DateFormatters.formatDurationHoursMinutes(session.duration))
          .font(.sapientiaHeading(24))
          .foregroundStyle(.primary)

        Text("total")
          .font(.sapientiaHeading(20))
          .fontWeight(.semibold)
          .foregroundStyle(SapientiaTheme.muted)
      }

      if let breakDuration = session.breakDuration, breakDuration > 0 {
        HStack(spacing: 6) {
          Image(systemName: "cup.and.saucer")
            .font(.sapientiaBody(13))
          Text("\(Int(breakDuration / 60))m")
            .monospacedDigit()
        }
        .font(.sapientiaBody(13))
        .foregroundStyle(SapientiaTheme.muted)
      }
    }
    .padding(.vertical, 6)
    .frame(maxWidth: .infinity, alignment: .leading)
    .contentShape(Rectangle())
  }
}

extension BlockedProfileSession {
  var breakDuration: TimeInterval? {
    guard let breakStartTime = breakStartTime,
      let breakEndTime = breakEndTime
    else {
      return nil
    }

    return breakEndTime.timeIntervalSince(breakStartTime)
  }
}
