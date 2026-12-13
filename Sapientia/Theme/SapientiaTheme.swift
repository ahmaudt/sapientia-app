import SwiftUI
import UIKit

/// Design tokens for the Sapientia prayer-book design system ("vellum and rubric").
/// Source of truth: the "Sapientia redesign" Claude Design canvas, whose palettes
/// are mirrored here. Light is vellum; dark is Compline. The rite (prayer, scan,
/// office, durations) keeps its own dark ground in both appearances.
///
/// The older token names (`paper`, `accent900`, the accent ramp) are kept as roles
/// so existing call sites inherit the new palette: `accent` is the steel action
/// fill, `accent700` steel action type, `accent900` the rite ground and `accent300`
/// the rite's gold.
enum SapientiaTheme {
  // MARK: - Fixed grounds
  /// Vellum: the light ground, and reversed type on the steel action fill.
  static let paper = Color(hex: "#FAF7F0")
  /// Ink: type on vellum.
  static let ink = Color(hex: "#1E1B16")

  /// Build an appearance-aware colour from a light/dark pair.
  private static func dynamic(light: Color, dark: Color) -> Color {
    Color(
      UIColor { traits in
        traits.userInterfaceStyle == .dark ? UIColor(dark) : UIColor(light)
      })
  }

  // MARK: - Core colors (appearance-aware)
  static let background = dynamic(light: paper, dark: Color(hex: "#12161A"))
  /// A tinted row: the current hour, a selected chip, a quiet panel.
  static let surface = dynamic(light: Color(hex: "#F2EDE1"), dark: Color(hex: "#1A2026"))
  /// Raised cards and fields.
  static let card = dynamic(light: Color(hex: "#FFFDF8"), dark: Color(hex: "#1A2026"))
  static let text = dynamic(light: ink, dark: Color(hex: "#ECE7DC"))
  static let secondaryText = dynamic(light: Color(hex: "#3A352C"), dark: Color(hex: "#CFCABF"))
  /// Captions and meta. Meets 4.5:1 on both grounds, unlike ink at 55%.
  static let muted = dynamic(light: Color(hex: "#625C51"), dark: Color(hex: "#A2A39F"))
  static let divider = dynamic(light: Color(hex: "#DED6C6"), dark: Color(hex: "#2A3139"))
  /// Outlines of fields, chips and secondary buttons.
  static let border = dynamic(light: Color(hex: "#C9BFAA"), dark: Color(hex: "#3A434D"))

  // MARK: - The prayer book's own colours
  /// Rubric red: labels, ℣ ℟, drop capitals, numerals. Never an action.
  static let rubric = dynamic(light: Color(hex: "#A3271C"), dark: Color(hex: "#EC8A7D"))
  /// Gold is ornament only (marks, rules, the rite's kickers).
  static let gold = Color(hex: "#B8871F")
  /// Gold when it has to be read as text.
  static let goldText = dynamic(light: Color(hex: "#8A6410"), dark: Color(hex: "#D9AE55"))
  static let done = dynamic(light: Color(hex: "#2F6B3A"), dark: Color(hex: "#7FC08C"))
  static let alert = dynamic(light: Color(hex: "#8A2B1E"), dark: Color(hex: "#F0A093"))

  // MARK: - Action (steel)
  /// The action fill. Fixed: steel reads in both appearances.
  static let accent = Color(hex: "#2C4F6E")
  /// Pressed state for the action fill.
  static let accentPressed = dynamic(light: Color(hex: "#23405A"), dark: Color(hex: "#3A6386"))

  // MARK: - Role ramp (kept names, new values)
  /// A quiet highlight fill (current row, selected chip).
  static let accent100 = surface
  static let accent200 = dynamic(light: Color(hex: "#E8E0CF"), dark: Color(hex: "#232A31"))
  /// The rite's gold, for kickers and marks on the dark ground.
  static let accent300 = Color(hex: "#D9AE55")
  static let accent400 = Color(hex: "#D9AE55")
  static let accent500 = Color(hex: "#7E9BB3")
  static let accent600 = Color(hex: "#4E6F8C")
  /// Action *type* (links, labels): steel on vellum, pale steel on Compline.
  static let accent700 = dynamic(light: Color(hex: "#2C4F6E"), dark: Color(hex: "#9CC4E0"))
  /// Type on an `accent100` highlight.
  static let accent800 = accent700
  /// The rite ground: prayer, scan, office and durations, dark in both modes.
  static let accent900 = Color(hex: "#14181C")

  // MARK: - Neutral ramp (warm)
  static let neutral100 = Color(hex: "#F7F3EA")
  static let neutral200 = surface
  static let neutral300 = Color(hex: "#DED6C6")
  static let neutral500 = Color(hex: "#A39B8B")
  static let neutral700 = muted
  static let neutral900 = Color(hex: "#2A2620")

  // MARK: - Spacing
  static let space1: CGFloat = 3.4
  static let space2: CGFloat = 6.8
  static let space3: CGFloat = 10.2
  static let space4: CGFloat = 13.6
  static let space6: CGFloat = 20.4
  static let space8: CGFloat = 27.2

  // MARK: - The rite
  /// Type on the rite ground. Fixed: the rite is light-on-dark in both modes.
  static let riteInk = Color(hex: "#ECE7DC")
  static let riteHair = Color(hex: "#2A3139")
  /// The light action fill on the rite ground ("Amen", "Begin").
  static let riteActionFill = riteInk
  static let riteActionInk = ink

  static func onDark(_ opacity: Double = 1.0) -> Color {
    riteInk.opacity(opacity)
  }
}

// MARK: - Typography
/// EB Garamond is the only reading face; Cinzel is kept for the wordmark and drop
/// capitals. Garamond's small x-height reads about a tenth smaller than the Barlow
/// sizes the call sites were tuned for, so sizes are scaled once here.
private let garamondScale: CGFloat = 1.1

extension Font {
  /// Headings, numerals and buttons.
  static func sapientiaHeading(_ size: CGFloat) -> Font {
    .custom("EBGaramond-Regular", size: size * garamondScale)
  }

  /// Body copy.
  static func sapientiaBody(_ size: CGFloat) -> Font {
    .custom("EBGaramond-Regular", size: size * garamondScale)
  }

  /// Emphasised body copy.
  static func sapientiaBodyMedium(_ size: CGFloat) -> Font {
    .custom("EBGaramond-Medium", size: size * garamondScale)
  }

  /// Italic: subtitles, the people's responses, rubrics.
  static func sapientiaItalic(_ size: CGFloat) -> Font {
    .custom("EBGaramond-Italic", size: size * garamondScale)
  }

  /// Tracked small capitals for labels.
  static func sapientiaLabel(_ size: CGFloat = 12) -> Font {
    .custom("EBGaramond-Medium", size: size)
  }

  /// Cinzel: the wordmark and drop capitals only.
  static func sapientiaCapital(_ size: CGFloat) -> Font {
    .custom("Cinzel-SemiBold", size: size)
  }
}

// MARK: - Prayer type
extension View {
  /// A spoken line of the rite — versicle, psalm, hymn, chapter or collect.
  /// Every one is set in the same face, size and leading so a page reads as
  /// one text; who is speaking is carried by `opacity` alone.
  func prayerText(_ opacity: Double = 1.0) -> some View {
    font(.sapientiaBody(18))
      .lineSpacing(6)
      .foregroundColor(SapientiaTheme.onDark(opacity))
  }

  /// A rubric or editorial note: read, not said, so it is set in italic.
  func rubricText() -> some View {
    font(.sapientiaItalic(14))
      .lineSpacing(3)
      .foregroundColor(SapientiaTheme.onDark(0.62))
  }
}

extension Text {
  /// Tracked-capital label (the prayer book's section heads). Callers that pass
  /// mixed case should add `.textCase(.uppercase)`.
  func sapientiaKicker(color: Color = SapientiaTheme.accent700) -> Text {
    self
      .font(.sapientiaLabel(12))
      .kerning(1.9)
      .foregroundColor(color)
  }
}

// MARK: - Scroll edges
extension View {
  /// iOS 26 softens a scroll view's top edge toward white, which shows as a pale
  /// band over vellum and Compline. The grounds here run to the edge instead.
  @ViewBuilder
  func sapientiaScrollEdge() -> some View {
    if #available(iOS 26.0, *) {
      scrollEdgeEffectHidden(true, for: .top)
    } else {
      self
    }
  }
}
