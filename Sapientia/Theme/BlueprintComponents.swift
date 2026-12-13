import SwiftUI

// Shared components in the prayer-book style: hairlines rather than boxes, a
// tinted panel with a 2pt bar for anything that needs setting apart, sentence-case
// Garamond on buttons, and tracked capitals only for labels. The "Blueprint" names
// are kept from the previous design system so call sites need not change.

// MARK: - Card

/// A quiet panel: the tinted row ground with a 2pt bar on its leading edge,
/// the way the canvas sets apart the collect, a notice or a held session.
struct BlueprintCard<Content: View>: View {
  var padding: CGFloat = SapientiaTheme.space4
  var bar: Color = SapientiaTheme.gold
  @ViewBuilder var content: () -> Content

  var body: some View {
    HStack(alignment: .top, spacing: 0) {
      Rectangle().fill(bar).frame(width: 2)
      content()
        .frame(maxWidth: .infinity, alignment: .leading)
        .padding(padding)
    }
    .fixedSize(horizontal: false, vertical: true)
    .background(SapientiaTheme.surface)
  }
}

// MARK: - Buttons

/// The steel action, or on the rite ground the light one ("Amen", "Begin").
struct BlueprintPrimaryButtonStyle: ButtonStyle {
  var fontSize: CGFloat = 17
  var fill: Color = SapientiaTheme.accent
  var pressedFill: Color = SapientiaTheme.accentPressed
  var ink: Color = SapientiaTheme.paper

  /// The variant for the rite ground.
  static var onDark: BlueprintPrimaryButtonStyle {
    BlueprintPrimaryButtonStyle(
      fill: SapientiaTheme.riteActionFill,
      pressedFill: SapientiaTheme.riteActionFill.opacity(0.85),
      ink: SapientiaTheme.riteActionInk)
  }

  func makeBody(configuration: Configuration) -> some View {
    configuration.label
      .font(.sapientiaBody(fontSize))
      .kerning(0.4)
      .foregroundColor(ink)
      .frame(maxWidth: .infinity, minHeight: 52)
      .padding(.horizontal, SapientiaTheme.space4)
      .background(configuration.isPressed ? pressedFill : fill)
      .clipShape(RoundedRectangle(cornerRadius: 4, style: .continuous))
      .contentShape(Rectangle())
  }
}

/// An outlined secondary action.
struct BlueprintSecondaryButtonStyle: ButtonStyle {
  var fontSize: CGFloat = 15
  var foreground: Color = SapientiaTheme.text
  var borderColor: Color = SapientiaTheme.border

  func makeBody(configuration: Configuration) -> some View {
    configuration.label
      .font(.sapientiaBody(fontSize))
      .foregroundColor(foreground)
      .padding(.vertical, SapientiaTheme.space2)
      .padding(.horizontal, SapientiaTheme.space4)
      .frame(minHeight: 36)
      .background(configuration.isPressed ? SapientiaTheme.surface : Color.clear)
      .overlay(
        RoundedRectangle(cornerRadius: 4, style: .continuous).stroke(borderColor, lineWidth: 1)
      )
      .contentShape(Rectangle())
  }
}

// MARK: - Segmented picker

/// Segments divided by hairlines; the chosen one fills with steel.
struct SapientiaSegmentedPicker<Option: Hashable>: View {
  let options: [Option]
  let label: (Option) -> String
  @Binding var selection: Option
  var isDisabled: (Option) -> Bool = { _ in false }

  var body: some View {
    HStack(spacing: 0) {
      ForEach(Array(options.enumerated()), id: \.element) { index, option in
        let selected = option == selection
        let disabled = isDisabled(option)
        Button {
          if !disabled { selection = option }
        } label: {
          Text(label(option))
            .font(.sapientiaBody(15))
            .lineLimit(1)
            .minimumScaleFactor(0.8)
            .frame(maxWidth: .infinity, minHeight: 40)
            .foregroundColor(
              selected
                ? SapientiaTheme.paper
                : (disabled ? SapientiaTheme.muted.opacity(0.6) : SapientiaTheme.secondaryText)
            )
            .background(selected ? SapientiaTheme.accent : Color.clear)
        }
        .buttonStyle(.plain)
        .accessibilityAddTraits(selected ? .isSelected : [])
        if index < options.count - 1 {
          Rectangle()
            .fill(SapientiaTheme.border)
            .frame(width: 1)
        }
      }
    }
    .fixedSize(horizontal: false, vertical: true)
    .clipShape(RoundedRectangle(cornerRadius: 4, style: .continuous))
    .overlay(
      RoundedRectangle(cornerRadius: 4, style: .continuous).stroke(
        SapientiaTheme.border, lineWidth: 1))
  }
}

// MARK: - Toggle

/// A 50x30 switch: steel when on, an outlined hairline track when off.
struct BlueprintToggleStyle: ToggleStyle {
  var offTrack: Color = SapientiaTheme.divider
  var offBorder: Color = SapientiaTheme.border
  var offKnob: Color = Color(hex: "#FFFDF8")

  /// The variant for the rite ground.
  static var onDark: BlueprintToggleStyle {
    BlueprintToggleStyle(
      offTrack: .clear,
      offBorder: SapientiaTheme.riteInk.opacity(0.45),
      offKnob: SapientiaTheme.riteInk.opacity(0.85))
  }

  func makeBody(configuration: Configuration) -> some View {
    HStack {
      configuration.label
      Spacer()
      ZStack(alignment: configuration.isOn ? .trailing : .leading) {
        Capsule()
          .fill(configuration.isOn ? SapientiaTheme.accent : offTrack)
          .overlay(Capsule().stroke(configuration.isOn ? Color.clear : offBorder, lineWidth: 1))
        Circle()
          .fill(configuration.isOn ? Color(hex: "#FFFDF8") : offKnob)
          .shadow(color: .black.opacity(0.22), radius: 1, y: 1)
          .frame(width: 24, height: 24)
          .padding(3)
      }
      .frame(width: 50, height: 30)
      .onTapGesture {
        withAnimation(.easeInOut(duration: 0.15)) {
          configuration.isOn.toggle()
        }
      }
    }
    .accessibilityElement(children: .combine)
    .accessibilityValue(configuration.isOn ? "On" : "Off")
    .accessibilityAddTraits(.isButton)
    .accessibilityAction { configuration.isOn.toggle() }
  }
}

// MARK: - Section header

/// A tracked-capital label with a hairline beneath, opening a list.
struct SectionHeaderLabel: View {
  let title: String
  var color: Color = SapientiaTheme.accent700

  var body: some View {
    VStack(alignment: .leading, spacing: SapientiaTheme.space2) {
      Text(title)
        .sapientiaKicker(color: color)
        .textCase(.uppercase)
        .accessibilityAddTraits(.isHeader)
      Rectangle()
        .fill(SapientiaTheme.divider)
        .frame(height: 1)
    }
    .padding(.top, SapientiaTheme.space4)
  }
}

// MARK: - Radio row

/// A round radio with a title and optional caption.
struct SapientiaRadioRow: View {
  let title: String
  let subtitle: String?
  let isSelected: Bool
  let action: () -> Void

  var body: some View {
    Button(action: action) {
      HStack(spacing: SapientiaTheme.space4) {
        ZStack {
          Circle()
            .strokeBorder(
              isSelected ? SapientiaTheme.accent700 : SapientiaTheme.border,
              lineWidth: 1.5)
          if isSelected {
            Circle()
              .fill(SapientiaTheme.accent700)
              .padding(5)
          }
        }
        .frame(width: 20, height: 20)
        VStack(alignment: .leading, spacing: 2) {
          Text(title)
            .font(.sapientiaBody(17))
            .foregroundColor(SapientiaTheme.text)
          if let subtitle {
            Text(subtitle)
              .font(.sapientiaBody(13))
              .foregroundColor(SapientiaTheme.muted)
          }
        }
        Spacer()
      }
      .padding(.vertical, SapientiaTheme.space3)
      .contentShape(Rectangle())
    }
    .buttonStyle(.plain)
    .accessibilityAddTraits(isSelected ? [.isButton, .isSelected] : .isButton)
  }
}
