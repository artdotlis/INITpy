# SPDX-FileCopyrightText: 2026 Artur Lissin
#
# SPDX-License-Identifier: Unlicense

"""Environment variable updates for a generated project."""

from pathlib import Path
from typing import Any

from scaffolder.template import render_template


def update_envs(path: Path, context: dict[str, Any], /) -> None:
    """Render the root ``package.env`` and ``bin/lint/lint_env.sh``.

    Args:
        path: Root of the generated project.
        context: Template variables.
    """
    (path / "package.env").write_text(
        render_template("root/package.env.jinja", context), encoding="utf-8"
    )
    (path / "bin" / "lint" / "lint_env.sh").write_text(
        render_template("lint/lint_env.sh.jinja", context), encoding="utf-8"
    )
