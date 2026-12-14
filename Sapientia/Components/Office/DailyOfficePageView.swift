import SwiftUI

/// One page of Morning or Evening Prayer, set like the Little Hours: ink on
/// the reading ground, rubric for labels and marks, the people's part in
/// italic.
struct DailyOfficePageView: View {
  let page: DailyOfficePage

  var body: some View {
    switch page {
    case .ordinary(_, let texts):
      VStack(alignment: .leading, spacing: SapientiaTheme.space8) {
        ForEach(Array(texts.enumerated()), id: \.offset) { _, text in
          OrdinaryTextView(text: text)
        }
      }

    case .psalm(let psalm, let index, let count, let gloria):
      // The same page the Little Hours turn: pointed verses, then the Gloria.
      OfficePageView(page: .psalm(psalm, index: index, of: count, gloria: gloria))

    case .lesson(let ordinal, let passage, let announce, let ending):
      lessonPage(ordinal: ordinal, passage: passage, announce: announce, ending: ending)

    case .collects(let dayName, let collect, let texts):
      VStack(alignment: .leading, spacing: SapientiaTheme.space8) {
        VStack(alignment: .leading, spacing: SapientiaTheme.space3) {
          officeKicker("The Collect of the Day")
          Text(dayName)
            .readingRubric()
            .fullyLaidOut()
          Text(collect)
            .readingText()
            .fullyLaidOut()
        }
        ForEach(Array(texts.enumerated()), id: \.offset) { _, text in
          OrdinaryTextView(text: text)
        }
      }
    }
  }

  private func lessonPage(
    ordinal: String, passage: Passage, announce: String?, ending: OrdinaryText?
  ) -> some View {
    VStack(alignment: .leading, spacing: SapientiaTheme.space4) {
      officeKicker("\(ordinal) · \(passage.display)")
      if let announce {
        Text(announce)
          .readingText(0.78, italic: true)
          .fullyLaidOut()
      }
      ForEach(Array(passage.paragraphs.enumerated()), id: \.offset) { _, paragraph in
        versedText(paragraph)
          .readingText()
          .fullyLaidOut()
      }
      if let ending {
        OrdinaryLinesView(lines: ending.lines, pointed: false)
          .padding(.top, SapientiaTheme.space3)
      }
    }
  }
}

/// A fixed text: its title in rubric, any subtitle and rubric, then the lines.
struct OrdinaryTextView: View {
  let text: OrdinaryText

  var body: some View {
    VStack(alignment: .leading, spacing: SapientiaTheme.space3) {
      let title = text.title.trimmingCharacters(in: CharacterSet(charactersIn: ". "))
      if !title.isEmpty {
        officeKicker(title)
      }
      if !text.subtitle.isEmpty {
        Text(text.subtitle)
          .readingRubric()
          .fullyLaidOut()
      }
      if !text.rubric.isEmpty {
        Text(text.rubric)
          .readingRubric()
          .fullyLaidOut()
      }
      OrdinaryLinesView(lines: text.lines, pointed: text.pointed)
    }
  }
}

struct OrdinaryLinesView: View {
  let lines: [OrdinaryText.Line]
  let pointed: Bool

  var body: some View {
    VStack(alignment: .leading, spacing: pointed ? SapientiaTheme.space2 : SapientiaTheme.space3) {
      ForEach(Array(lines.enumerated()), id: \.offset) { _, line in
        let people = line.speaker == "People"
        (pointed ? pointedText(line.text) : Text(line.text))
          // The officiant leads; the people answer in italic, as in the hours.
          .readingText(people ? 0.78 : 1.0, italic: people)
          .fullyLaidOut()
      }
    }
  }
}

/// A lesson paragraph with its inline verse numbers set small in rubric.
///
/// The bundle writes a verse number as digits standing alone before the
/// verse's first word ("… sure. 2 For thou hast …"), or a joined pair as
/// "7–8 "; the RSV spells numbers in the text itself as words, so standalone
/// digits are verse numbers.
func versedText(_ paragraph: String) -> Text {
  var text = Text("")
  var rest = Substring(paragraph)
  while let match = rest.firstMatch(of: /(^|\s)(\d{1,3}(?:–\d{1,3})?)\s(?=\D)/) {
    text = text + Text(rest[..<match.range.lowerBound]) + Text(match.1)
    text =
      text
      + Text(match.2)
      .font(.sapientiaLabel(11))
      .foregroundColor(SapientiaTheme.rubric)
      .baselineOffset(5) + Text(" ")
    rest = rest[match.range.upperBound...]
  }
  return text + Text(rest)
}
