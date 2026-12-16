import SwiftUI

// The reader's chrome, shared by the Little Hours and by Morning and Evening
// Prayer: the hour in rubric and the day above, a hairline, and below it a way
// back to the previous page beside Continue or Amen.

struct OfficeReaderHeader: View {
  let leading: String
  let trailing: String
  let onClose: () -> Void

  var body: some View {
    HStack(alignment: .firstTextBaseline) {
      // The designs show no way out of the office. In a full-screen cover that
      // would strand the user, and leaving early must be possible (it records
      // nothing), so a hairline dismiss sits here.
      Button(action: onClose) {
        Image(systemName: "xmark")
          .font(.system(size: 15, weight: .light))
          .foregroundColor(SapientiaTheme.muted)
          .frame(width: 44, height: 44)
          .contentShape(Rectangle())
      }
      .buttonStyle(.plain)
      .accessibilityLabel("Leave the office")

      Text(leading)
        .font(.sapientiaLabel(12))
        .kerning(1.9)
        .textCase(.uppercase)
        .foregroundColor(SapientiaTheme.rubric)

      Spacer(minLength: SapientiaTheme.space4)

      Text(trailing)
        .font(.sapientiaLabel(11))
        .kerning(1.8)
        .textCase(.uppercase)
        .foregroundColor(SapientiaTheme.muted)
        .multilineTextAlignment(.trailing)
    }
    .padding(.leading, SapientiaTheme.space6 - 12)
    .padding(.trailing, SapientiaTheme.space8)
    .padding(.top, SapientiaTheme.space3)
    .padding(.bottom, SapientiaTheme.space2)
    .overlay(alignment: .bottom) {
      Rectangle().fill(SapientiaTheme.divider).frame(height: 1)
    }
  }
}

struct OfficeReaderFooter: View {
  let page: OfficeReaderPage
  let onBack: () -> Void
  let onAdvance: () -> Void
  let onFinish: () -> Void

  var body: some View {
    VStack(alignment: .leading, spacing: SapientiaTheme.space4) {
      Rectangle()
        .fill(SapientiaTheme.divider)
        .frame(height: 1)

      if page.isFinal {
        HStack(alignment: .center, spacing: SapientiaTheme.space4) {
          backButton
          Button("Amen", action: onFinish)
            .buttonStyle(BlueprintPrimaryButtonStyle())
        }
        .padding(.horizontal, SapientiaTheme.space8)
        .padding(.top, SapientiaTheme.space2)
      } else {
        HStack(alignment: .center, spacing: SapientiaTheme.space4) {
          backButton
          if let note = page.footerNote {
            Text(note)
              .font(.sapientiaItalic(14))
              .foregroundColor(SapientiaTheme.muted)
          }
          Spacer(minLength: 0)
          Button(page.actionLabel, action: onAdvance)
            .buttonStyle(BlueprintSecondaryButtonStyle(fontSize: 16))
        }
        .padding(.horizontal, SapientiaTheme.space8)
      }
    }
    .padding(.bottom, SapientiaTheme.space6)
  }

  /// The designs give only Continue, so a page once turned could not be read
  /// again. A chevron, flush with the text above it, turns back one page.
  @ViewBuilder private var backButton: some View {
    if page.canGoBack {
      Button(action: onBack) {
        Image(systemName: "chevron.left")
          .font(.system(size: 17, weight: .regular))
          .foregroundColor(SapientiaTheme.text)
          .frame(width: 44, height: 44, alignment: .leading)
          .contentShape(Rectangle())
      }
      .buttonStyle(.plain)
      .accessibilityLabel("Previous page")
    }
  }
}

/// Said plainly when the office cannot be shown, with a way out.
struct OfficeUnavailableView: View {
  let title: String
  let detail: String
  let onClose: () -> Void

  var body: some View {
    VStack(spacing: SapientiaTheme.space4) {
      Text(title)
        .font(.sapientiaHeading(22))
        .foregroundColor(SapientiaTheme.text)
      Text(detail)
        .font(.sapientiaBody(15))
        .foregroundColor(SapientiaTheme.muted)
        .fixedSize(horizontal: false, vertical: true)
      Button("Close", action: onClose)
        .buttonStyle(BlueprintSecondaryButtonStyle())
        .padding(.top, SapientiaTheme.space4)
    }
    .padding(SapientiaTheme.space8)
    .multilineTextAlignment(.center)
  }
}
