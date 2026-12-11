# SPDX-FileCopyrightText: 2026 Artur Lissin
#
# SPDX-License-Identifier: Unlicense

"""Jinja template rendering for scaffolded config files."""

import json
from functools import partial
from pathlib import Path
from typing import Any, Final

from jinja2 import Environment
from jinja2 import FileSystemLoader
from jinja2 import StrictUndefined
from jinja2.environment import Template as JinjaTemplate

TEMPLATES_DIR: Final[Path] = Path(__file__).resolve().parent / "templates"
"""Directory holding the packaged Jinja templates."""


# JSON string escaping is valid TOML too, so one filter serves both.
_QUOTE: Final = partial(json.dumps, ensure_ascii=False)


def load_template(
    template_name: str,
    variable_start_string: str = "{{",
    variable_end_string: str = "}}",
    /,
) -> JinjaTemplate:
    """Load (read + compile) a template without rendering it.

    Raises ``TemplateNotFound`` if the file is missing and
    ``TemplateSyntaxError`` if the source is malformed.
    """
    env = Environment(
        loader=FileSystemLoader(str(TEMPLATES_DIR)),
        autoescape=False,  # noqa: S701
        trim_blocks=True,
        lstrip_blocks=True,
        keep_trailing_newline=True,
        undefined=StrictUndefined,
        variable_start_string=variable_start_string,
        variable_end_string=variable_end_string,
    )
    env.filters["quoted"] = _QUOTE
    return env.get_template(template_name)


def render_template(
    template_name: str,
    context: dict[str, Any],
    /,
    variable_start_string: str = "{{",
    variable_end_string: str = "}}",
) -> str:
    """Render a scaffolded config template to its full target content.

    Args:
        template_name: Name of the template relative to ``templates/``,
            e.g. ``root/package.env.jinja``.
        context: Variables passed to the template. Undefined variables
            raise (StrictUndefined) so missing context fails loudly.
        variable_start_string: Jinja variable open delimiter. Defaults to a
            double brace; use a non-colliding pair (e.g. ``[[`` / ``]]``) for
            files that already contain double braces (GitHub Actions).
        variable_end_string: Jinja variable close delimiter.

    Returns:
        The fully rendered file content.
    """
    template = load_template(template_name, variable_start_string, variable_end_string)
    return template.render(**context)
