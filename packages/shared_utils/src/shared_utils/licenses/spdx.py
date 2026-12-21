# SPDX-FileCopyrightText: 2026 Artur Lissin
#
# SPDX-License-Identifier: Unlicense

"""SPDX header and license helpers."""

from collections.abc import Collection
from pathlib import Path

from reuse.comment import CommentParseError
from reuse.comment import CommentStyle
from reuse.comment import EmptyCommentStyle
from reuse.comment import get_comment_style
from reuse.download import put_license_in_file
from reuse.header import contains_reuse_info

from shared_utils.core.text import block_end
from shared_utils.core.text import next_line


def _find_spdx_block(
    text: str, style_cls: type[CommentStyle], /
) -> tuple[int, int] | None:
    """Find the first SPDX comment block in `text`.

    Args:
        text: File content to scan.
        style_cls: Comment style to match against.

    Returns:
        A tuple of the block start and end offsets, or ``None`` if no SPDX
        block is found or the style cannot express comments.
    """
    if issubclass(style_cls, EmptyCommentStyle):
        return None
    start = 0
    while start < len(text):
        try:
            comment = style_cls.comment_at_first_character(text[start:])
        except CommentParseError:
            start = next_line(text, start)
            continue
        if contains_reuse_info(comment):
            return start, block_end(text, start, comment)
        start = next_line(text, start)
    return None


def strip_spdx_headers(path: Path, /, *, keep: Collection[str] = ()) -> None:
    """Remove SPDX headers and .license files from a directory tree.

    Args:
        path: Root directory to scan
        keep: Relative posix paths whose headers must survive, for files
            that cannot be re-annotated by the reuse tooling.
    """
    for fpath in path.rglob("*"):
        if not fpath.is_file():
            continue
        if fpath.name.endswith(".license"):
            fpath.unlink()
            continue
        if fpath.relative_to(path).as_posix() in keep:
            continue
        data = fpath.read_bytes()
        if b"SPDX" not in data:
            continue
        try:
            text = data.decode()
        except UnicodeDecodeError:
            continue
        style_cls = get_comment_style(fpath)
        if style_cls is None:
            continue
        found = _find_spdx_block(text, style_cls)
        if found is None:
            continue
        start, end = found
        before = text[:start]
        after = text[end:].lstrip()
        fpath.write_text(before + after, encoding="utf-8", newline="")


def write_license(path: Path, license_name: str, /) -> None:
    """Download and write the SPDX license text to a file.

    Args:
        path: Path to the target license file.
        license_name: SPDX license identifier to fetch.

    Raises:
        FileNotFoundError: If the existing license file is absent.
    """
    if not path.is_file():
        raise FileNotFoundError(f"license file missing: {path}")
    path.unlink()
    put_license_in_file(license_name, path)
