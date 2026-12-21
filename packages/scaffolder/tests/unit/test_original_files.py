# SPDX-FileCopyrightText: 2026 Artur Lissin
#
# SPDX-License-Identifier: Unlicense

"""Verify each per-original-file fixture resolves to a present file."""

import json
from pathlib import Path

import pytest
from shared_utils.core.names import scoped_package_name

pytest_plugins = ("tests.fixture.template",)

ORIGINAL_FIXTURES = [
    "original_pyproject_toml",
    "original_package_json",
    "original_lefthook_yml",
    "original_pnpm_workspace_yaml",
    "original_justfile",
    "original_gitignore",
    "original_dockerignore",
    "original_package_env",
    "original_readme_md",
    "original_package_toml",
    "original_devcontainer_json",
    "original_github_mac_win_test_yml",
    "original_github_lin_lint_yml",
    "original_lint_env_sh",
    "original_licenses_sh",
    "original_wrap_sh",
    "original_docs_index_md",
    "original_docs_imprint_md",
    "original_docs_vitepress_config_toml",
    "original_docs_package_json",
]


@pytest.mark.parametrize("fixture_name", ORIGINAL_FIXTURES)
def test_original_file_fixture_resolves(
    request: pytest.FixtureRequest, fixture_name: str
) -> None:
    """The per-original-file fixture yields an existing, non-empty file."""
    path: Path = request.getfixturevalue(fixture_name)
    assert path.is_file(), f"missing original: {fixture_name} -> {path}"
    assert path.stat().st_size > 0, f"empty original: {path}"


def test_every_package_manifest_is_scoped() -> None:
    """Name every ``packages/<dir>/package.json`` ``@<project>/<dir>``."""
    root = Path(__file__).resolve().parents[4]
    project = json.loads((root / "package.json").read_text())["name"]
    manifests = sorted((root / "packages").glob("*/package.json"))
    assert manifests
    for manifest in manifests:
        name = json.loads(manifest.read_text())["name"]
        assert name == scoped_package_name(project, manifest.parent.name)
