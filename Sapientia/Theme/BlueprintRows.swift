import SwiftUI

// List rows and the stat grid: a list is a tracked-capital label with a hairline
// under it and a hairline under each row; a stat grid is hairline-divided cells.

// MARK: - List row

/// The single row used across the Setup/Records/System screens: a title,
/// optional caption, an optional trailing value/control, and a bottom
/// hairline. Replaces every grouped-list `Form` row.
struct BlueprintListRow<Trailing: View>: View {
  let title: String
  var caption: String? = nil
  var titleFont: Font = .sapientiaBody(17)
  var onTap: (() -> Void)? = nil
  @ViewBuilder var trailing: () -> Trailing

  var body: some View {
    Button {
      onTap?()
    } label: {
      HStack(alignment: .center, spacing: SapientiaTheme.space3) {
        VStack(alignment: .leading, spacing: 2) {
          Text(title)
            .font(titleFont)
            .foregroundColor(SapientiaTheme.text)
          if let caption {
            Text(caption)
              .font(.sapientiaBody(13))
              .foregroundColor(SapientiaTheme.muted)
          }
        }
        Spacer(minLength: SapientiaTheme.space3)
        trailing()
      }
      .padding(.vertical, SapientiaTheme.space4)
      .contentShape(Rectangle())
    }
    .buttonStyle(.plain)
    .disabled(onTap == nil)
    .overlay(alignment: .bottom) {
      Rectangle()
        .fill(SapientiaTheme.divider)
        .frame(height: 1)
    }
  }
}

extension BlueprintListRow where Trailing == SwiftUI.EmptyView {
  init(title: String, caption: String? = nil, onTap: (() -> Void)? = nil) {
    self.init(
      title: title, caption: caption, onTap: onTap, trailing: { SwiftUI.EmptyView() })
  }
}

/// Convenience trailing: a muted value string (right-aligned meta).
struct BlueprintRowValue: View {
  let value: String
  var color: Color = SapientiaTheme.muted
  var body: some View {
    Text(value)
      .font(.sapientiaBody(15))
      .foregroundColor(color)
  }
}

/// Convenience trailing: an accent "action" word (e.g. Edit / Remove).
struct BlueprintRowAction: View {
  let label: String
  let action: () -> Void
  var body: some View {
    Button(label, action: action)
      .font(.sapientiaBody(15))
      .foregroundColor(SapientiaTheme.accent700)
      .buttonStyle(.plain)
  }
}

// MARK: - Form section

/// A blueprint section: an uppercase header with a rule under it, the
/// content stacked directly on the ground (rows separate themselves), and
/// an optional muted footer. Replaces `Form`/`Section` grouped cards.
struct BlueprintFormSection<Content: View>: View {
  let title: String?
  var footer: String? = nil
  @ViewBuilder var content: () -> Content

  var body: some View {
    VStack(alignment: .leading, spacing: 0) {
      if let title {
        SectionHeaderLabel(title: title)
      }
      content()
      if let footer {
        Text(footer)
          .font(.sapientiaBody(13))
          .lineSpacing(3)
          .foregroundColor(SapientiaTheme.muted)
          .padding(.top, SapientiaTheme.space3)
      }
    }
  }
}

// MARK: - Stat grid

struct BlueprintStatCell: Identifiable {
  let id = UUID()
  let value: String
  let label: String
  let action: (() -> Void)?
}

/// Two or three cells divided by hairlines: a Garamond numeral over a
/// tracked-capital label. Each cell has its OWN optional tap.
struct BlueprintStatGrid: View {
  let cells: [BlueprintStatCell]
  var numeralSize: CGFloat = 30

  var body: some View {
    HStack(spacing: 1) {
      ForEach(cells) { cell in
        Button {
          cell.action?()
        } label: {
          VStack(alignment: .leading, spacing: 2) {
            Text(cell.value)
              .font(.sapientiaHeading(numeralSize))
              .foregroundColor(SapientiaTheme.text)
            Text(cell.label)
              .font(.sapientiaLabel(11))
              .kerning(1.6)
              .textCase(.uppercase)
              .foregroundColor(SapientiaTheme.muted)
          }
          .frame(maxWidth: .infinity, maxHeight: .infinity, alignment: .leading)
          .padding(.vertical, SapientiaTheme.space4)
          .padding(.horizontal, SapientiaTheme.space4)
          .background(SapientiaTheme.background)
          .contentShape(Rectangle())
        }
        .buttonStyle(.plain)
        .disabled(cell.action == nil)
      }
    }
    .background(SapientiaTheme.divider)
    .overlay(alignment: .top) { Rectangle().fill(SapientiaTheme.divider).frame(height: 1) }
    .overlay(alignment: .bottom) { Rectangle().fill(SapientiaTheme.divider).frame(height: 1) }
    .fixedSize(horizontal: false, vertical: true)
  }
}
