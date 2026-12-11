# SPDX-FileCopyrightText: 2026 Artur Lissin
#
# SPDX-License-Identifier: Unlicense

"""Unit tests for shared_utils.core.text."""

import pytest

from shared_utils.core.text import block_end
from shared_utils.core.text import line_end
from shared_utils.core.text import next_line


class TestLineEnd:
    """Tests for line_end."""

    def test_finds_next_break(self) -> None:
        """Return the offset of the next line break."""
        assert line_end("ab\nc", 0) == 2

    def test_returns_length_without_break(self) -> None:
        """Return the text length when no line break follows."""
        assert line_end("abc", 0) == 3


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("a\nb", 2),
        ("a\r\nb", 3),
        ("a\rb", 2),
        ("a\u0085b", 2),
    ],
)
class TestNextLine:
    """Tests for next_line."""

    def test_skips_line_break(self, text: str, expected: int) -> None:
        """Return the offset of the line that follows, or the text length."""
        assert next_line(text, 0) == expected
        assert next_line(text, expected) == len(text)


@pytest.mark.parametrize(
    ("text", "block", "expected"),
    [
        ("a\nb", "a", 1),
        ("ab\nc", "ax", 1),
        ("a\r\nb", "a\nb", 4),
        ("a\rb", "a\nb", 3),
        ("a\u0085b", "a\nb", 3),
    ],
)
def test_block_end(text: str, block: str, expected: int) -> None:
    """Match normalised blocks against the original line breaks."""
    assert block_end(text, 0, block) == expected
