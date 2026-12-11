# SPDX-FileCopyrightText: 2026 Artur Lissin
#
# SPDX-License-Identifier: Unlicense

"""Line-break aware text helpers."""

from typing import Final

LINE_BREAKS: Final[str] = "\r\n\x0b\x0c\x1c\x1d\x1e\x85\u2028\u2029"
"""Characters that ``str.splitlines`` treats as line boundaries."""


def line_end(text: str, start: int, /) -> int:
    """Return the offset of the line break at or after `start`.

    Args:
        text: Text to scan.
        start: Offset to begin at.

    Returns:
        Offset of the next line break, or ``len(text)`` if none follows.
    """
    i = start
    while i < len(text) and text[i] not in LINE_BREAKS:
        i += 1
    return i


def next_line(text: str, start: int, /) -> int:
    """Return the offset of the line that follows `start`.

    Args:
        text: Text to scan.
        start: Offset to begin at.

    Returns:
        Offset of the next line, or ``len(text)`` after the last line.
    """
    end = line_end(text, start)
    if text.startswith("\r\n", end):
        return end + 2
    return end + 1 if end < len(text) else end


def block_end(text: str, start: int, block: str, /) -> int:
    r"""Return the offset just past `block`, which begins at `start`.

    ``reuse`` returns comment blocks with normalised line endings, so
    ``len(block)`` under-counts on CRLF input and cannot be used as an
    offset. Matching the block against the original text character by
    character keeps the offsets exact.

    Args:
        text: Text that holds the block.
        start: Offset where the block begins in `text`.
        block: Block whose line endings are normalised to ``\\n``.

    Returns:
        Offset just past the block in `text`.
    """
    end = start
    i = 0
    while i < len(block) and end < len(text):
        if text[end] == block[i]:
            end += 1
            i += 1
        elif block[i] == "\n" and text[end] in LINE_BREAKS:
            end += 2 if text.startswith("\r\n", end) else 1
            i += 1
        else:
            break
    return end
