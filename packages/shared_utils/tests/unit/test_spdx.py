# SPDX-FileCopyrightText: 2026 Artur Lissin
#
# SPDX-License-Identifier: Unlicense

"""Unit tests for shared_utils.licenses.spdx."""

from pathlib import Path

from unittest.mock import patch

import pytest
from reuse.comment import PythonCommentStyle
from reuse.comment import UncommentableCommentStyle

from shared_utils.licenses.spdx import (
    _find_spdx_block,
    strip_spdx_headers,
    write_license,
)


class TestFindSpdxBlock:
    """Tests for _find_spdx_block."""

    def test_returns_none_when_no_spdx(self) -> None:
        """Return None for text with no SPDX block."""
        result = _find_spdx_block("# hello world", PythonCommentStyle)
        assert result is None

    def test_returns_none_for_uncommentable_style(self) -> None:
        """Do not treat the whole file as a block for uncommentable styles."""
        # REUSE-IgnoreStart
        text = "# SPDX-License-Identifier: MIT\n"
        # REUSE-IgnoreEnd
        assert _find_spdx_block(text, UncommentableCommentStyle) is None

    def test_returns_block_when_spdx_exists(self) -> None:
        """Return the offset and content of an SPDX comment block."""
        # REUSE-IgnoreStart
        text = "# SPDX-License-Identifier: MIT"
        # REUSE-IgnoreEnd
        result = _find_spdx_block(text, PythonCommentStyle)
        assert result is not None
        _start, end = result
        assert _start == 0
        assert "SPDX" in text[_start:end]

    def test_skips_lines_without_spdx(self) -> None:
        """Find the block even when preceding lines lack SPDX markers."""
        # REUSE-IgnoreStart
        text = "# no spdx\n# SPDX-License-Identifier: CC0-1.0"
        # REUSE-IgnoreEnd
        result = _find_spdx_block(text, PythonCommentStyle)
        assert result is not None
        _start, end = result
        assert "SPDX" in text[_start:end]

    def test_skips_leading_non_comment_line(self) -> None:
        """Skip a leading code line and find the SPDX block below it."""
        # REUSE-IgnoreStart
        text = "x = 1\n# SPDX-License-Identifier: MIT"
        # REUSE-IgnoreEnd
        result = _find_spdx_block(text, PythonCommentStyle)
        assert result is not None
        assert result[0] == len("x = 1\n")


class TestStripSpdxHeaders:
    """Tests for strip_spdx_headers."""

    def test_removes_spdx_from_file(self, tmp_path: Path) -> None:
        """Remove SPDX headers from a file."""
        f = tmp_path / "file.py"
        f.write_text("# SPDX-License-Identifier: MIT\n# Copyright 2024\n\nprint('hi')\n")
        strip_spdx_headers(tmp_path)
        text = f.read_text()
        assert "SPDX" not in text
        assert "print('hi')" in text

    def test_removes_crlf_spdx_block(self, tmp_path: Path) -> None:
        """Strip the whole header from a file with CRLF line endings."""
        f = tmp_path / "file.toml"
        # REUSE-IgnoreStart
        f.write_bytes(
            b"# SPDX-FileCopyrightText: 2026 A\r\n"
            b"#\r\n"
            b"# SPDX-License-Identifier: CC0-1.0\r\n"
            b"\r\n"
            b"[project]\r\n"
        )
        # REUSE-IgnoreEnd
        strip_spdx_headers(tmp_path)
        assert f.read_bytes() == b"[project]\r\n"

    def test_removes_cr_spdx_block(self, tmp_path: Path) -> None:
        """Strip the whole header from a file with bare CR line endings."""
        f = tmp_path / "file.toml"
        # REUSE-IgnoreStart
        f.write_bytes(
            b"# SPDX-FileCopyrightText: 2026 A\r"
            b"#\r"
            b"# SPDX-License-Identifier: CC0-1.0\r"
            b"\r"
            b"[project]\r"
        )
        # REUSE-IgnoreEnd
        strip_spdx_headers(tmp_path)
        assert f.read_bytes() == b"[project]\r"

    def test_removes_license_file(self, tmp_path: Path) -> None:
        """Delete the companion .license file."""
        (tmp_path / "MIT.license").write_text("license text")
        strip_spdx_headers(tmp_path)
        assert not (tmp_path / "MIT.license").exists()

    def test_skips_files_without_spdx(self, tmp_path: Path) -> None:
        """Leave files that contain no SPDX block unchanged."""
        f = tmp_path / "no_spdx.py"
        f.write_text("print('hello')\n")
        strip_spdx_headers(tmp_path)
        assert f.read_text() == "print('hello')\n"

    def test_handles_none_comment_style(self, tmp_path: Path) -> None:
        """Leave the file unchanged when no comment style is detected."""
        f = tmp_path / "file.py"
        f.write_text("# Contains SPDX somewhere\nprint('hi')\n")
        with patch("shared_utils.licenses.spdx.get_comment_style", return_value=None):
            strip_spdx_headers(tmp_path)
        assert f.read_text() == "# Contains SPDX somewhere\nprint('hi')\n"

    def test_handles_spdx_but_not_valid_block(self, tmp_path: Path) -> None:
        """Keep the text when SPDX is not part of a valid comment block."""
        f = tmp_path / "file.py"
        f.write_text("# SPDX not valid here\nprint('hi')\n")
        strip_spdx_headers(tmp_path)
        assert "SPDX" in f.read_text()

    def test_skips_directories(self, tmp_path: Path) -> None:
        """Ignore directories found while walking the tree."""
        (tmp_path / "sub").mkdir()
        (tmp_path / "sub" / "keep.txt").write_text("x")
        strip_spdx_headers(tmp_path)
        assert (tmp_path / "sub" / "keep.txt").read_text() == "x"

    def test_skips_non_utf8_files(self, tmp_path: Path) -> None:
        """Leave binary files containing the SPDX marker untouched."""
        f = tmp_path / "blob.bin"
        data = b"\xff\xfeSPDX\x80\x00"
        f.write_bytes(data)
        strip_spdx_headers(tmp_path)
        assert f.read_bytes() == data


class TestWriteLicense:
    """Tests for write_license."""

    def test_writes_license_file(self, tmp_path: Path) -> None:
        """Download the license text into the target file."""
        lic_file = tmp_path / "LICENSE"
        lic_file.write_text("old content")
        with patch("shared_utils.licenses.spdx.put_license_in_file") as mock_put:
            write_license(lic_file, "MIT")
            mock_put.assert_called_once_with("MIT", lic_file)

    def test_raises_without_existing_file(self, tmp_path: Path) -> None:
        """Raise FileNotFoundError when the target file is absent."""
        with pytest.raises(FileNotFoundError, match="license file missing"):
            write_license(tmp_path / "LICENSE", "MIT")
