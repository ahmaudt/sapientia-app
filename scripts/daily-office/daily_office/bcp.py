"""Read passages of the 1928 and 1662 Prayer Books, to check covert's texts.

The pages are the cached transcriptions under sources/bcp/ (justus.anglican.org
for 1928, eskimo.com/~lhowell for 1662). Rubrics and speaker labels are set in
<em> on both sites and are dropped, so what is compared is what is said.
"""

from __future__ import annotations

import difflib
import html as htmllib
import re
from pathlib import Path

EM_RE = re.compile(r"<em\b[^>]*>.*?</em>", re.S | re.I)
DROP_CAP_IMG_RE = re.compile(r'<img\b[^>]*\balt="([A-Za-z])"[^>]*>', re.I)
BLOCK_TAG_RE = re.compile(
    r"</?(p|br|div|td|tr|th|table|center|h\d|li|ul|ol|blockquote)\b[^>]*>", re.I
)
TAG_RE = re.compile(r"<[^>]+>")
WORD_RE = re.compile(r"[a-z]+")
TOKEN_RE = re.compile(r"[A-Za-z’'-]+")


class BcpError(ValueError):
    """Raised when a passage cannot be found in a cached page."""


def flatten(path: Path) -> str:
    raw = path.read_bytes()
    try:
        page = raw.decode("utf-8")
    except UnicodeDecodeError:
        page = raw.decode("cp1252")
    page = re.sub(r"<!--.*?-->", "", page, flags=re.S)
    page = DROP_CAP_IMG_RE.sub(r"\1", page)
    # Both sites set rubrics and speaker labels in <em>, and drop them here --
    # all but a lone "Amen.", which 1928 also sets in <em> and which is said.
    # <i> is kept: 1662 uses it for the people's part ("Christ, have mercy
    # upon us.") and both use it for "Amen."
    page = EM_RE.sub(
        lambda m: " Amen. " if re.fullmatch(r"\s*Amen\.?\s*", TAG_RE.sub("", m.group(0))) else " ",
        page,
    )
    page = BLOCK_TAG_RE.sub(" ", page)
    page = TAG_RE.sub("", page)  # inline tags join: L<font>ORD</font> -> LORD
    page = htmllib.unescape(page).replace("\xa0", " ")
    return re.sub(r"\s+", " ", page)


def words(text: str) -> list[str]:
    """Lower-case words; punctuation, hyphens, apostrophes, ✠ and ¶ ignored."""
    text = text.lower().replace("’", "").replace("'", "").replace("-", "")
    return WORD_RE.findall(text)


def passage(
    text: str, start: str, end: str, occurrence: int = 1, end_occurrence: int = 1
) -> str:
    """The text from the ``occurrence``-th ``start`` through the
    ``end_occurrence``-th ``end`` after it.

    Matching is on words, so case, punctuation and line breaks do not matter.
    """
    tokens = []
    for match in TOKEN_RE.finditer(text):
        word = "".join(words(match.group(0)))
        if word:
            tokens.append((word, match.start(), match.end()))
    flat = [t for t, _, _ in tokens]
    first, last = words(start), words(end)
    found = 0
    for i in range(len(flat) - len(first) + 1):
        if flat[i : i + len(first)] == first:
            found += 1
            if found == occurrence:
                ends = 0
                for j in range(i, len(flat) - len(last) + 1):
                    if flat[j : j + len(last)] == last:
                        ends += 1
                        if ends == end_occurrence:
                            return text[tokens[i][1] : tokens[j + len(last) - 1][2]]
                raise BcpError(f"no {end!r} x{end_occurrence} after {start!r}")
    raise BcpError(f"{start!r} occurs {found} times, wanted occurrence {occurrence}")


def differences(ours: str, theirs: str) -> list[tuple[str, str]]:
    """Every place the two texts' words differ, as (ours, theirs) phrases."""
    a, b = words(ours), words(theirs)
    out: list[tuple[str, str]] = []
    matcher = difflib.SequenceMatcher(a=a, b=b, autojunk=False)
    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag != "equal":
            out.append((" ".join(a[i1:i2]), " ".join(b[j1:j2])))
    return out
