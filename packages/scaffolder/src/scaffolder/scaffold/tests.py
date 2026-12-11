# SPDX-FileCopyrightText: 2026 Artur Lissin
#
# SPDX-License-Identifier: Unlicense

"""Test wiring (lefthook + CI) for a generated project."""

from pathlib import Path
from typing import Any

from scaffolder.template import render_template

_CI_WORKFLOWS = ("github/mac_win_test.yml.jinja", "github/lin_lint.yml.jinja")


def update_tests(path: Path, context: dict[str, Any], /) -> None:
    """Render the lefthook and CI workflow files from whole-file templates.

    Args:
        path: Root of the generated project.
        context: Template variables.
    """
    (path / "lefthook.yml").write_text(
        render_template("root/lefthook.yml.jinja", context), encoding="utf-8"
    )
    for template in _CI_WORKFLOWS:
        name = template.rsplit("/", 1)[-1].removesuffix(".jinja")
        (path / ".github" / "workflows" / name).write_text(
            render_template(
                template,
                context,
                variable_start_string="[[",
                variable_end_string="]]",
            ),
            encoding="utf-8",
        )
