# SPDX-FileCopyrightText: 2026 Artur Lissin
#
# SPDX-License-Identifier: Unlicense

"""Root project configuration for a generated project."""

from pathlib import Path
from typing import Any

from scaffolder.template import render_template


def correct_core_project(path: Path, root_ctx: dict[str, Any], /) -> None:
    """Render the root config files and JSON metadata from whole-file templates.

    Args:
        path: Root of the generated project.
        root_ctx: Template variables for the root files.
    """
    (path / "pyproject.toml").write_text(
        render_template("root/pyproject.toml.jinja", root_ctx), encoding="utf-8"
    )
    if root_ctx["use_monorepo"]:
        (path / "pnpm-workspace.yaml").write_text(
            render_template("root/pnpm-workspace.yaml.jinja", root_ctx), encoding="utf-8"
        )
        (path / "package.json").write_text(
            render_template("root/package.json.jinja", root_ctx), encoding="utf-8"
        )
    if root_ctx["use_docs"] and root_ctx["use_monorepo"]:
        (path / "packages" / "docs" / "package.json").write_text(
            render_template("docs/package.json.jinja", root_ctx), encoding="utf-8"
        )
    (path / ".devcontainer" / "devcontainer.json").write_text(
        render_template("devcontainer/devcontainer.json.jinja", root_ctx),
        encoding="utf-8",
    )
    (path / "justfile").write_text(
        render_template("root/justfile.jinja", root_ctx), encoding="utf-8"
    )
    (path / ".gitignore").write_text(
        render_template("root/gitignore.jinja", root_ctx), encoding="utf-8"
    )
    (path / ".dockerignore").write_text(
        render_template("root/dockerignore.jinja", root_ctx), encoding="utf-8"
    )
    (path / "bin" / "lint" / "licenses.sh").write_text(
        render_template("lint/licenses.sh.jinja", root_ctx), encoding="utf-8"
    )
    (path / "bin" / "install").mkdir(parents=True, exist_ok=True)
    (path / "bin" / "install" / "wrap.sh").write_text(
        render_template("install/wrap.sh.jinja", root_ctx), encoding="utf-8"
    )
