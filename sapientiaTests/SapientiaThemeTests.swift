import SwiftUI
import UIKit
import XCTest

@testable import sapientia

final class SapientiaThemeTests: XCTestCase {

  private func assertRGB(
    _ color: Color,
    _ hex: UInt32,
    _ label: String,
    file: StaticString = #filePath,
    line: UInt = #line
  ) {
    let uiColor = UIColor(color)
    var r: CGFloat = 0
    var g: CGFloat = 0
    var b: CGFloat = 0
    var a: CGFloat = 0
    XCTAssertTrue(
      uiColor.getRed(&r, green: &g, blue: &b, alpha: &a),
      "\(label) not RGB-convertible", file: file, line: line)

    let expectedR = CGFloat((hex >> 16) & 0xFF) / 255
    let expectedG = CGFloat((hex >> 8) & 0xFF) / 255
    let expectedB = CGFloat(hex & 0xFF) / 255
    let tolerance: CGFloat = 1.5 / 255

    XCTAssertEqual(r, expectedR, accuracy: tolerance, "\(label) red", file: file, line: line)
    XCTAssertEqual(g, expectedG, accuracy: tolerance, "\(label) green", file: file, line: line)
    XCTAssertEqual(b, expectedB, accuracy: tolerance, "\(label) blue", file: file, line: line)
  }

  func testCoreColorTokens() {
    assertRGB(SapientiaTheme.background, 0xFAF7F0, "background")
    assertRGB(SapientiaTheme.surface, 0xF2EDE1, "surface")
    assertRGB(SapientiaTheme.text, 0x1E1B16, "text")
    assertRGB(SapientiaTheme.accent, 0x2C4F6E, "accent")
    assertRGB(SapientiaTheme.rubric, 0xA3271C, "rubric")
    assertRGB(SapientiaTheme.muted, 0x625C51, "muted")
  }

  func testRoleRamp() {
    assertRGB(SapientiaTheme.accent300, 0xD9AE55, "accent300 (rite gold)")
    assertRGB(SapientiaTheme.accent700, 0x2C4F6E, "accent700 (action type)")
    assertRGB(SapientiaTheme.accent900, 0x14181C, "accent900 (rite ground)")
    assertRGB(SapientiaTheme.riteInk, 0xECE7DC, "riteInk")
  }

  func testDarkAppearanceIsCompline() {
    let dark = UITraitCollection(userInterfaceStyle: .dark)
    func hex(_ c: Color) -> UInt32 {
      var r: CGFloat = 0
      var g: CGFloat = 0
      var b: CGFloat = 0
      var a: CGFloat = 0
      UIColor(c).resolvedColor(with: dark).getRed(&r, green: &g, blue: &b, alpha: &a)
      return UInt32(round(r * 255)) << 16 | UInt32(round(g * 255)) << 8 | UInt32(round(b * 255))
    }
    XCTAssertEqual(hex(SapientiaTheme.background), 0x12161A)
    XCTAssertEqual(hex(SapientiaTheme.text), 0xECE7DC)
    XCTAssertEqual(hex(SapientiaTheme.accent700), 0x9CC4E0)
  }

  func testSpacingScale() {
    XCTAssertEqual(SapientiaTheme.space1, 3.4)
    XCTAssertEqual(SapientiaTheme.space2, 6.8)
    XCTAssertEqual(SapientiaTheme.space3, 10.2)
    XCTAssertEqual(SapientiaTheme.space4, 13.6)
    XCTAssertEqual(SapientiaTheme.space6, 20.4)
    XCTAssertEqual(SapientiaTheme.space8, 27.2)
  }

  func testCustomFontsAreRegistered() {
    for name in [
      "EBGaramond-Regular", "EBGaramond-Medium", "EBGaramond-SemiBold", "EBGaramond-Italic",
      "Cinzel-Regular", "Cinzel-SemiBold",
    ] {
      XCTAssertNotNil(UIFont(name: name, size: 17), "\(name) missing")
    }
  }

  func testThemeManagerReturnsFixedAccent() {
    assertRGB(ThemeManager.shared.themeColor, 0x2C4F6E, "themeColor")
  }
}
