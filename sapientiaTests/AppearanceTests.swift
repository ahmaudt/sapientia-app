import SwiftUI
import UIKit
import XCTest

@testable import sapientia

/// Covers the light/dark refresh: the `AppearanceSetting` mapping and the
/// appearance-aware theme tokens (vellum and Compline), plus the fixed tokens
/// that keep the rite dark in either mode.
final class AppearanceTests: XCTestCase {

  private func rgba(
    _ color: Color, _ style: UIUserInterfaceStyle
  ) -> (r: CGFloat, g: CGFloat, b: CGFloat, a: CGFloat) {
    let resolved = UIColor(color).resolvedColor(
      with: UITraitCollection(userInterfaceStyle: style))
    var r: CGFloat = 0
    var g: CGFloat = 0
    var b: CGFloat = 0
    var a: CGFloat = 0
    resolved.getRed(&r, green: &g, blue: &b, alpha: &a)
    return (r, g, b, a)
  }

  private func assertHex(
    _ color: Color,
    _ style: UIUserInterfaceStyle,
    _ hex: UInt32,
    _ label: String,
    alpha: CGFloat = 1,
    file: StaticString = #filePath,
    line: UInt = #line
  ) {
    let c = rgba(color, style)
    let er = CGFloat((hex >> 16) & 0xFF) / 255
    let eg = CGFloat((hex >> 8) & 0xFF) / 255
    let eb = CGFloat(hex & 0xFF) / 255
    let tol: CGFloat = 1.5 / 255
    XCTAssertEqual(c.r, er, accuracy: tol, "\(label) red", file: file, line: line)
    XCTAssertEqual(c.g, eg, accuracy: tol, "\(label) green", file: file, line: line)
    XCTAssertEqual(c.b, eb, accuracy: tol, "\(label) blue", file: file, line: line)
    XCTAssertEqual(c.a, alpha, accuracy: 0.02, "\(label) alpha", file: file, line: line)
  }

  // MARK: - AppearanceSetting

  func testColorSchemeMapping() {
    XCTAssertEqual(AppearanceSetting.light.colorScheme, .light)
    XCTAssertEqual(AppearanceSetting.dark.colorScheme, .dark)
    XCTAssertNil(AppearanceSetting.system.colorScheme, "System defers to the device")
  }

  func testCasesOrderAndLabels() {
    XCTAssertEqual(AppearanceSetting.allCases, [.light, .dark, .system])
    XCTAssertEqual(AppearanceSetting.light.label, "Light")
    XCTAssertEqual(AppearanceSetting.dark.label, "Dark")
    XCTAssertEqual(AppearanceSetting.system.label, "System")
  }

  func testRawValueRoundTrip() {
    for setting in AppearanceSetting.allCases {
      XCTAssertEqual(AppearanceSetting(rawValue: setting.rawValue), setting)
    }
    XCTAssertNil(AppearanceSetting(rawValue: "nonsense"))
  }

  // MARK: - Appearance-aware tokens (vellum by day, Compline by night)

  func testBackgroundSwapsGrounds() {
    assertHex(SapientiaTheme.background, .light, 0xFAF7F0, "background light")
    assertHex(SapientiaTheme.background, .dark, 0x12161A, "background dark")
  }

  func testTextSwapsGrounds() {
    assertHex(SapientiaTheme.text, .light, 0x1E1B16, "text light")
    assertHex(SapientiaTheme.text, .dark, 0xECE7DC, "text dark")
  }

  func testDividerFollowsGround() {
    assertHex(SapientiaTheme.divider, .light, 0xDED6C6, "divider light")
    assertHex(SapientiaTheme.divider, .dark, 0x2A3139, "divider dark")
  }

  func testRubricLightensForCompline() {
    assertHex(SapientiaTheme.rubric, .light, 0xA3271C, "rubric light")
    assertHex(SapientiaTheme.rubric, .dark, 0xEC8A7D, "rubric dark")
  }

  func testAccentTypeDeepOnVellumPaleOnCompline() {
    assertHex(SapientiaTheme.accent700, .light, 0x2C4F6E, "accent700 light")
    assertHex(SapientiaTheme.accent700, .dark, 0x9CC4E0, "accent700 dark")
  }

  func testAccentPressedPerMode() {
    assertHex(SapientiaTheme.accentPressed, .light, 0x23405A, "accentPressed light")
    assertHex(SapientiaTheme.accentPressed, .dark, 0x3A6386, "accentPressed dark")
  }

  // MARK: - Fixed tokens (the rite reads the same in both modes)

  func testAccentFillHoldsInBothModes() {
    assertHex(SapientiaTheme.accent, .light, 0x2C4F6E, "accent light")
    assertHex(SapientiaTheme.accent, .dark, 0x2C4F6E, "accent dark")
  }

  func testRiteGroundHoldsInBothModes() {
    assertHex(SapientiaTheme.accent900, .light, 0x14181C, "rite light")
    assertHex(SapientiaTheme.accent900, .dark, 0x14181C, "rite dark")
  }

  func testOnDarkIsRiteInkInBothModes() {
    assertHex(SapientiaTheme.onDark(), .light, 0xECE7DC, "onDark light")
    assertHex(SapientiaTheme.onDark(), .dark, 0xECE7DC, "onDark dark")
  }

  func testPaperAndInkAreFixed() {
    assertHex(SapientiaTheme.paper, .light, 0xFAF7F0, "paper light")
    assertHex(SapientiaTheme.paper, .dark, 0xFAF7F0, "paper dark")
    assertHex(SapientiaTheme.ink, .light, 0x1E1B16, "ink light")
    assertHex(SapientiaTheme.ink, .dark, 0x1E1B16, "ink dark")
  }
}
