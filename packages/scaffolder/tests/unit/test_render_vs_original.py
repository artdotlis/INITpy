# SPDX-FileCopyrightText: 2026 Artur Lissin
#
# SPDX-License-Identifier: Unlicense

"""Compare each template's render against its original project file.

One test per whole-file template (except the hand-curated README). Most tests
render the template with the current project's ``context`` and compare it
byte-for-byte to the original file it reproduces. The root ``pyproject.toml``
is compared as parsed TOML because package-specific sections differ. Any drift
is a failure.
"""

import re
import tomllib
from pathlib import Path
from typing import Any

import pytest

pytest_plugins = ("tests.fixture.template",)


def _assert_render_matches(template: Any, context: dict[str, object]) -> None:
    """Render ``template`` and compare it to its original on disk."""
    rendered = template.render(context)
    original = template.target_path.read_text(encoding="utf-8")
    assert rendered == original, (
        f"drift: {template.name} render != original {template.target}"
    )


def _recipe_headers(justfile: str) -> list[str]:
    """Return the justfile recipe header lines (``name[:params]:``).

    Args:
        justfile: The justfile content to scan.
    """
    pattern = re.compile(r"^[\w-]+(?:\s+[\w-]+)*:\s*$")
    lines = justfile.splitlines()
    return [
        line
        for line in lines
        if line and not line[0].isspace() and not line.startswith("set")
        if pattern.match(line)
    ]


class TestRenderMatchesOriginal:
    """Each template render matches its original file."""

    def test_root_pyproject_toml(
        self,
        root_pyproject_toml_jinja: Any,
        context: dict[str, object],
        original_pyproject_toml: Path,
    ) -> None:
        """``root/pyproject.toml.jinja`` -> ``pyproject.toml``.

        Package-specific sections differ because the scaffolded project has one
        package while this repo has two. Everything else is compared as parsed
        TOML.
        """
        rendered = tomllib.loads(root_pyproject_toml_jinja.render(context))
        original = tomllib.loads(original_pyproject_toml.read_text(encoding="utf-8"))
        for doc in (rendered, original):
            doc["tool"]["uv"].pop("sources")
            doc["dependency-groups"].pop("mono")
            doc["tool"]["pyrefly"].pop("search-path")
            doc["tool"]["vulture"].pop("paths")
        assert rendered == original

    def test_root_package_json(
        self, root_package_json_jinja: Any, context: dict[str, object]
    ) -> None:
        """``root/package.json.jinja`` -> ``package.json``."""
        _assert_render_matches(root_package_json_jinja, context)

    def test_root_lefthook_yml(
        self, root_lefthook_yml_jinja: Any, context: dict[str, object]
    ) -> None:
        """``root/lefthook.yml.jinja`` -> ``lefthook.yml``.

        The full file cannot match: the original runs test jobs for its real
        packages (plus ``coverage report``), while the template emits the single
        scaffolded ``{{ package_name }}`` step. So the rendered static content
        (everything up to the first test job) is asserted to be a contiguous
        substring of the original, and the dynamic package job is checked in
        the render separately.
        """
        rendered = root_lefthook_yml_jinja.render(context)
        original = root_lefthook_yml_jinja.target_path.read_text(encoding="utf-8")
        package_line = f"        - name: {context['package_name']}"
        rendered_prefix = rendered.split(package_line, 1)[0]
        assert rendered_prefix in original
        assert package_line in rendered

    def test_root_pnpm_workspace_yaml(
        self, request: pytest.FixtureRequest, context: dict[str, object]
    ) -> None:
        """``root/pnpm-workspace.yaml.jinja`` -> ``pnpm-workspace.yaml``."""
        _assert_render_matches(
            request.getfixturevalue("root_pnpm-workspace_yaml_jinja"), context
        )

    def test_root_justfile(
        self, request: pytest.FixtureRequest, context: dict[str, object]
    ) -> None:
        """``root/justfile.jinja`` -> ``justfile``.

        The full file cannot match: the original generates API refs for its two
        real packages and builds both wheels, while the template emits the
        single scaffolded ``{{ package_name }}``. So the rendered static
        content (everything up to the first package-specific line) is asserted
        to be a contiguous substring of the original, and the dynamic line is
        checked in the render separately.
        """
        fixture = request.getfixturevalue("root_justfile_jinja")
        rendered = fixture.render(context)
        original = fixture.target_path.read_text(encoding="utf-8")
        package_line = f'    "$UVE" run griffe2md {context["package_name"]}'
        rendered_prefix = rendered.split(package_line, 1)[0]
        assert rendered_prefix in original
        assert package_line in rendered

        rendered_headers = _recipe_headers(rendered)
        original_headers = set(_recipe_headers(original))
        assert all(h in original_headers for h in rendered_headers)

    def test_root_gitignore(
        self, root_gitignore_jinja: Any, context: dict[str, object]
    ) -> None:
        """``root/gitignore.jinja`` -> ``.gitignore``."""
        _assert_render_matches(root_gitignore_jinja, context)

    def test_root_dockerignore(
        self, root_dockerignore_jinja: Any, context: dict[str, object]
    ) -> None:
        """``root/dockerignore.jinja`` -> ``.dockerignore``."""
        _assert_render_matches(root_dockerignore_jinja, context)

    def test_root_package_env(
        self, root_package_env_jinja: Any, context: dict[str, object]
    ) -> None:
        """``root/package.env.jinja`` -> ``package.env``.

        The full file cannot match: the original is this multi-package repo (the
        second package's ``PKG_SHA`` and the scaffolder's ``SCAF_OUTPUT_DIR`` are
        INITpy-specific and sit below the template-controlled region), while the
        template emits the single scaffolded ``{{ package_name }}`` package. So
        the rendered static content (everything up to the package var) is
        asserted to be a contiguous substring of the original, and the dynamic
        package line is checked in the render separately.
        """
        rendered = root_package_env_jinja.render(context)
        original = root_package_env_jinja.target_path.read_text(encoding="utf-8")
        package_line = f"PKG_SCA=packages/{context['package_name']}"
        rendered_prefix = rendered.split(package_line, 1)[0]
        assert rendered_prefix in original
        assert package_line in rendered

    def test_root_package_toml(
        self, root_package_toml_jinja: Any, context: dict[str, object]
    ) -> None:
        """``root/package.toml.jinja`` -> a package ``pyproject.toml``.

        The repo original is a fully configured package, so byte or parsed
        equality with the rendered stub does not hold; assert the fields
        the scaffolder derives from the context instead.
        """
        rendered = tomllib.loads(root_package_toml_jinja.render(context))
        package_name = str(context["package_name"])
        assert rendered["project"]["name"] == context["package_dist_name"]
        assert rendered["project"]["description"] == context["description"]
        assert rendered["project"]["authors"] == [
            {"name": context["author_name"], "email": context["author_email"]}
        ]
        assert rendered["tool"]["coverage"]["run"]["source"] == [package_name]
        assert (
            rendered["tool"]["coverage"]["run"]["data_file"]
            == f".coverage.{package_name}"
        )

    def test_devcontainer_devcontainer_json(
        self,
        devcontainer_devcontainer_json_jinja: Any,
        context: dict[str, object],
    ) -> None:
        """``devcontainer/devcontainer.json.jinja`` -> the devcontainer config.

        The full file cannot match: the original is the INITpy repo itself, where
        the root compose is the production scaffolder service and the dev
        container adds ``dev.docker-compose.yml``. A generated project has no
        production compose, so ``remove_prod_docker`` promotes the dev compose to
        the root and the template emits only that single compose file.
        """
        rendered = devcontainer_devcontainer_json_jinja.render(context)
        original = devcontainer_devcontainer_json_jinja.target_path.read_text(
            encoding="utf-8"
        )
        original_single = original.replace(
            '["../docker-compose.yml", "dev.docker-compose.yml"]',
            '["../docker-compose.yml"]',
        )
        assert rendered == original_single

    def test_github_mac_win_test_yml(
        self, github_mac_win_test_yml_jinja: Any, context: dict[str, object]
    ) -> None:
        """``github/mac_win_test.yml.jinja`` -> ``.github/workflows/mac_win_test.yml``.

        The full file cannot match: the original runs test steps for its two real
        packages (plus ``coverage report``), while the template emits the single
        scaffolded ``{{ package_name }}`` step. So the rendered static content
        (everything up to the first package step) is asserted to be a contiguous
        substring of the original, and the dynamic package step is checked in
        the render separately.
        """
        rendered = github_mac_win_test_yml_jinja.render(context)
        original = github_mac_win_test_yml_jinja.target_path.read_text(encoding="utf-8")
        package_line = f"            - name: Run {context['package_name']} tests"
        rendered_prefix = rendered.split(package_line, 1)[0]
        assert rendered_prefix in original
        assert package_line in rendered

    def test_github_lin_lint_yml(
        self, github_lin_lint_yml_jinja: Any, context: dict[str, object]
    ) -> None:
        """``github/lin_lint.yml.jinja`` -> ``.github/workflows/lin_lint.yml``.

        The full file cannot match: the original carries no ``{{ package_name }}``
        step, while the template appends the scaffolded one at the end. So the
        rendered static content (everything up to the appended step) is asserted
        to be a contiguous substring of the original, and the dynamic package
        step is checked in the render separately.
        """
        rendered = github_lin_lint_yml_jinja.render(context)
        original = github_lin_lint_yml_jinja.target_path.read_text(encoding="utf-8")
        package_line = f"            - name: Run {context['package_name']} tests"
        rendered_prefix = rendered.split(package_line, 1)[0]
        assert rendered_prefix in original
        assert package_line in rendered

    def test_lint_lint_env_sh(
        self, lint_lint_env_sh_jinja: Any, context: dict[str, object]
    ) -> None:
        """``lint/lint_env.sh.jinja`` -> ``bin/lint/lint_env.sh``."""
        _assert_render_matches(lint_lint_env_sh_jinja, context)

    def test_lint_licenses_sh(
        self, lint_licenses_sh_jinja: Any, context: dict[str, object]
    ) -> None:
        """``lint/licenses.sh.jinja`` -> ``bin/lint/licenses.sh``."""
        _assert_render_matches(lint_licenses_sh_jinja, context)

    def test_install_wrap_sh(
        self, install_wrap_sh_jinja: Any, context: dict[str, object]
    ) -> None:
        """``install/wrap.sh.jinja`` -> ``bin/install/wrap.sh``."""
        _assert_render_matches(install_wrap_sh_jinja, context)

    def test_docs_index_md(
        self, docs_index_md_jinja: Any, context: dict[str, object]
    ) -> None:
        """The index render's static parts are part of the original.

        The full file cannot match: the original links the repo's own API
        page (``scaffolder``), while the template emits the scaffolded
        package name. So the static content is asserted to be present, and
        the dynamic package entry is checked separately.
        """
        rendered = docs_index_md_jinja.render(context)
        original = docs_index_md_jinja.target_path.read_text(encoding="utf-8")
        package_link = f"link: /ref/{context['package_name']}"
        rendered_prefix = rendered.split(package_link, 1)[0]
        assert rendered_prefix in original
        assert package_link in rendered

    def test_docs_imprint_md(
        self,
        docs_imprint_md_jinja: Any,
        context: dict[str, object],
        original_docs_imprint_md: Path,
    ) -> None:
        """The imprint render's static parts are part of the original.

        The project-specific line (name and maintainer) cannot match: the
        original carries the real project while the template emits the
        scaffolded name, and the original has an extra repository bullet. So
        the static content is asserted to be present in both, and the dynamic
        line is checked in the render separately.
        """
        rendered = docs_imprint_md_jinja.render(context)
        original = original_docs_imprint_md.read_text(encoding="utf-8")
        for line in (
            "# Imprint",
            f"SPDX-FileCopyrightText: {context['year']} {context['copyright_holder']}",
            f"- **License:** [{context['license']}](./license)",
            "This site is the project documentation",
        ):
            assert line in rendered, f"missing from render: {line!r}"
            assert line in original, f"missing from original: {line!r}"
        assert (
            f"**{context['project_name']}** is maintained by {context['author_name']}"
            in rendered
        )

    def test_docs_vitepress_config_toml(
        self,
        docs_vitepress_config_toml_jinja: Any,
        context: dict[str, object],
    ) -> None:
        """``docs/vitepress_config.toml.jinja`` -> the VitePress config.

        The brand (title/description/base) and the ``socialLinks`` block differ
        by design (the original carries the real project brand and a GitHub
        link). The placeholder-driven lines (license, footer copyright, SPDX
        header) are asserted to match the original.
        """
        rendered = docs_vitepress_config_toml_jinja.render(context)
        original = docs_vitepress_config_toml_jinja.target_path.read_text(
            encoding="utf-8"
        )
        for line in (
            f'license = "{context["license"]}"',
            f'copyright = "Copyright © {context["year"]} {context["copyright_holder"]}"',
            f"# SPDX-FileCopyrightText: {context['year']} {context['copyright_holder']}",
        ):
            assert line in rendered, f"missing from render: {line!r}"
            assert line in original, f"missing from original: {line!r}"

    def test_docs_package_json(
        self, docs_package_json_jinja: Any, context: dict[str, object]
    ) -> None:
        """``docs/package.json.jinja`` -> ``packages/docs/package.json``."""
        _assert_render_matches(docs_package_json_jinja, context)
