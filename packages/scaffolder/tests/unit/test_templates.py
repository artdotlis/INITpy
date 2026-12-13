# SPDX-FileCopyrightText: 2026 Artur Lissin
#
# SPDX-License-Identifier: Unlicense

"""Unit tests for the per-template fixtures.

Every shipped ``.jinja`` template is exposed as its own fixture function
(``a/b.toml.jinja`` -> ``a_b_toml_jinja``). Each of those fixtures is resolved
by name and the ``Template`` it yields is loaded (read + compiled from the
templates directory) to prove the template file is present and well-formed.
"""

import pytest
from jinja2 import Template as JinjaTemplate

pytest_plugins = ("tests.fixture.template",)

TEMPLATE_PATHS = [
    "root/pyproject.toml.jinja",
    "root/package.json.jinja",
    "root/lefthook.yml.jinja",
    "root/pnpm-workspace.yaml.jinja",
    "root/justfile.jinja",
    "root/gitignore.jinja",
    "root/dockerignore.jinja",
    "root/package.env.jinja",
    "root/README.md.jinja",
    "root/package.toml.jinja",
    "devcontainer/devcontainer.json.jinja",
    "github/mac_win_test.yml.jinja",
    "github/lin_lint.yml.jinja",
    "lint/lint_env.sh.jinja",
    "lint/licenses.sh.jinja",
    "install/wrap.sh.jinja",
    "docs/index.md.jinja",
    "docs/imprint.md.jinja",
    "docs/vitepress_config.toml.jinja",
    "docs/package.json.jinja",
]


def _fixture_name(path: str) -> str:
    """Fixture function name for a template path (same mapping the module uses)."""
    return path.replace("/", "_").replace(".", "_")


@pytest.mark.parametrize("path", TEMPLATE_PATHS)
def test_template_fixture_loads(request: pytest.FixtureRequest, path: str) -> None:
    """The per-template fixture resolves and its template file loads."""
    template = request.getfixturevalue(_fixture_name(path))
    jinja_template = template.load()
    assert template.path.is_file()
    assert isinstance(jinja_template, JinjaTemplate)
    assert jinja_template.name == template.name


def test_pnpm_workspace_without_docs_drops_docs_deps(
    request: pytest.FixtureRequest, context: dict[str, object]
) -> None:
    """A monorepo without docs keeps only the root lint tooling."""
    template = request.getfixturevalue("root_pnpm-workspace_yaml_jinja")
    rendered = template.render({**context, "use_docs": False})
    assert "packages:" not in rendered
    for dep in ("vitepress", "vite", "vue", "vitest", "toml", "esbuild"):
        assert dep not in rendered
    assert "oxlint" in rendered


def test_dockerignore_without_docs_has_no_vitepress(
    request: pytest.FixtureRequest, context: dict[str, object]
) -> None:
    """The docs build output is only ignored when docs are kept."""
    template = request.getfixturevalue("root_dockerignore_jinja")
    assert "vitepress" not in template.render({**context, "use_docs": False})
    assert "vitepress" in template.render(context)


def test_justfile_without_docs_has_no_docs_component(
    request: pytest.FixtureRequest, context: dict[str, object]
) -> None:
    """A monorepo without docs offers py and all, but still locks pnpm."""
    template = request.getfixturevalue("root_justfile_jinja")
    rendered = template.render({**context, "use_docs": False})
    assert "docs)" not in rendered
    assert "(use py or all)" in rendered
    assert '"$PNPME" install --lockfile-only' in rendered
