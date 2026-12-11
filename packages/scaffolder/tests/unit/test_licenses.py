# SPDX-FileCopyrightText: 2026 Artur Lissin
#
# SPDX-License-Identifier: Unlicense

"""Unit tests for scaffolder.scaffold.licenses."""

from pathlib import Path
from unittest.mock import patch

import pytest

from scaffolder.scaffold.licenses import (
    _validate_license,
    clear_licenses_dir,
    configure_licenses,
    license_copyright_flags,
)

pytest_plugins = ("tests.fixture.template",)


def _fake_write_plain(path: Path, license_name: str, /) -> None:
    """Write a placeholder-free license instead of downloading it."""
    del license_name
    Path(path).write_text("license text\n")


def _fake_write_mit(path: Path, license_name: str, /) -> None:
    """Write an MIT-shaped license with SPDX placeholders."""
    del license_name
    Path(path).write_text("Copyright (c) <year> <copyright holders>\n")


class TestClearLicensesDir:
    """Tests for clear_licenses_dir."""

    def test_removes_files_from_licenses_dir(self, tmp_path: Path) -> None:
        """Delete every file inside the LICENSES directory."""
        lic = tmp_path / "LICENSES"
        lic.mkdir()
        (lic / "MIT.txt").write_text("license")
        (lic / "APACHE.txt").write_text("license")
        clear_licenses_dir(tmp_path)
        assert not any(lic.iterdir())

    def test_noop_when_no_licenses_dir(self, tmp_path: Path) -> None:
        """Do nothing when the LICENSES directory is absent."""
        clear_licenses_dir(tmp_path)  # should not raise


class TestValidateLicense:
    """Tests for _validate_license."""

    def test_known_license_passes(self) -> None:
        """Accept a known SPDX license identifier."""
        _validate_license("MIT")  # should not raise

    def test_unknown_license_raises(self) -> None:
        """Raise ValueError for an unknown SPDX license identifier."""
        with pytest.raises(ValueError, match="Unknown SPDX license"):
            _validate_license("NONEXISTENT_LICENSE_XYZ")


class TestLicenseCopyrightFlags:
    """Tests for license_copyright_flags."""

    def test_placeholder_license_reports_both(self) -> None:
        """MIT-style text carries holder and year placeholders."""
        with patch(
            "scaffolder.scaffold.licenses.download_license",
            return_value="Copyright (c) <year> <copyright holders>\n",
        ):
            assert license_copyright_flags("MIT") == (True, True)

    def test_placeholder_free_license_reports_none(self) -> None:
        """CC0-style text carries no placeholders."""
        with patch(
            "scaffolder.scaffold.licenses.download_license",
            return_value="CC0 1.0 Universal\nNo copyright placeholder here\n",
        ):
            assert license_copyright_flags("CC0-1.0") == (False, False)

    def test_year_only_text_reports_year(self) -> None:
        """A year placeholder without a holder still flags the year."""
        with patch(
            "scaffolder.scaffold.licenses.download_license",
            return_value="Copyright (c) <year> the authors\n",
        ):
            assert license_copyright_flags("MIT") == (False, True)


class TestConfigureLicenses:
    """Tests for configure_licenses."""

    def test_clears_and_downloads_license(self, tmp_path: Path) -> None:
        """Clear LICENSES/ and write the license document."""
        (tmp_path / "LICENSES").mkdir()
        with patch(
            "scaffolder.scaffold.licenses.write_license",
            side_effect=_fake_write_plain,
        ) as mock_write:
            configure_licenses(tmp_path, "MIT", copyright_holder="Holder", year=2026)
        mock_write.assert_called_once_with(tmp_path / "LICENSE", "MIT")

    def test_populates_licenses_dir_with_reuse(self, tmp_path: Path) -> None:
        """Copy the project text and fetch the CC0 text for data files."""
        (tmp_path / "LICENSES").mkdir()
        with (
            patch(
                "scaffolder.scaffold.licenses.write_license",
                side_effect=_fake_write_mit,
            ),
            patch("scaffolder.scaffold.licenses.put_license_in_file") as mock_put,
        ):
            configure_licenses(
                tmp_path, "MIT", copyright_holder="Holder", year=2026, use_reuse=True
            )
        assert (tmp_path / "LICENSES" / "MIT.txt").read_text(encoding="utf-8") == (
            "Copyright (c) 2026 Holder\n"
        )
        mock_put.assert_called_once_with("CC0-1.0", tmp_path / "LICENSES" / "CC0-1.0.txt")

    def test_skips_licenses_dir_without_reuse(self, tmp_path: Path) -> None:
        """Leave LICENSES/ empty when the reuse tooling is removed."""
        (tmp_path / "LICENSES").mkdir()
        with patch(
            "scaffolder.scaffold.licenses.write_license",
            side_effect=_fake_write_mit,
        ):
            configure_licenses(tmp_path, "MIT", copyright_holder="Holder", year=2026)
        assert list((tmp_path / "LICENSES").iterdir()) == []

    def test_rejects_unknown_license(self, tmp_path: Path) -> None:
        """Fail before writing anything when the license is unknown."""
        with (
            pytest.raises(ValueError, match="Unknown SPDX license"),
            patch("scaffolder.scaffold.licenses.write_license") as mock_write,
        ):
            configure_licenses(tmp_path, "NOPE_XYZ", copyright_holder="Holder", year=2026)
        mock_write.assert_not_called()

    def test_fills_license_placeholders(self, tmp_path: Path) -> None:
        """Write the holder and year over the SPDX placeholders."""
        with patch(
            "scaffolder.scaffold.licenses.write_license",
            side_effect=_fake_write_mit,
        ):
            configure_licenses(tmp_path, "MIT", copyright_holder="Holder", year=2026)
        assert (tmp_path / "LICENSE").read_text() == "Copyright (c) 2026 Holder\n"
