# SPDX-FileCopyrightText: 2026 Artur Lissin
#
# SPDX-License-Identifier: Unlicense

"""Name sanitization utilities."""

import re


def sanitize_package_name(name: str, /) -> str:
    """Convert project name to valid Python package name.

    Args:
        name: The project name to sanitize

    Returns:
        A valid Python package name (lowercase, underscore-separated,
        no special characters, doesn't start with digit)
    """
    sanitized = name.lower().replace(" ", "_").replace("-", "_")
    sanitized = re.sub(r"[^a-z0-9_]", "", sanitized)
    if sanitized and sanitized[0].isdigit():
        sanitized = "_" + sanitized
    return sanitized or "project"


def sanitize_package_name_dep_group(name: str, /) -> str:
    """Convert a project name to a valid dependency group name.

    Args:
        name: The project name to sanitize.

    Returns:
        A lowercase, hyphen-separated group name with no special characters.
    """
    sanitized = name.lower().replace(" ", "-").replace("_", "-")
    sanitized = re.sub(r"[^a-z0-9-]", "", sanitized)
    if sanitized and sanitized[0].isdigit():
        sanitized = "-" + sanitized
    return sanitized or "project"


def package_scope(project_name: str, /) -> str:
    """Return the npm scope of a project.

    Args:
        project_name: The project name.

    Returns:
        The scope, for example ``@my-project``.
    """
    return f"@{sanitize_package_name_dep_group(project_name)}"


def scoped_package_name(project_name: str, package_name: str, /) -> str:
    """Return the full npm package name of a package inside a project.

    Args:
        project_name: The project name, used as the scope.
        package_name: The package name inside the project.

    Returns:
        The scoped name, for example ``@my-project/docs``.
    """
    package_slug = sanitize_package_name_dep_group(package_name)
    return f"{package_scope(project_name)}/{package_slug}"


def package_abbrev(package_name: str, /) -> str:
    """Return the uppercase three-letter abbreviation of a package name.

    Args:
        package_name: The package name to abbreviate.

    Returns:
        The first three characters of the name, uppercased.
    """
    return package_name.upper()[:3]


def package_env_var(package_name: str, /) -> str:
    """Return the environment variable name for a package.

    Args:
        package_name: The package name.

    Returns:
        The env var string, for example ``PKG_ABC``.
    """
    return f"PKG_{package_abbrev(package_name)}"


def package_env_file(package_name: str, /) -> str:
    """Return the env-file variable name for a package.

    Args:
        package_name: The package name.

    Returns:
        The env-file variable, for example ``ABC_ENV``.
    """
    return f"{package_abbrev(package_name)}_ENV"


def dotted_package_name(project_name: str, package_name: str) -> str:
    """Build the Python distribution name for a package.

    Python packaging rejects ``@`` and ``/`` in ``[project] name``, so the
    npm-style scope is written with a dot instead.

    Args:
        project_name: Project name as entered by the user.
        package_name: Package name as entered by the user.

    Returns:
        ``<project_slug>.<package_name>``; the package part keeps underscores.
    """
    project_slug = sanitize_package_name_dep_group(project_name)
    package_slug = sanitize_package_name(package_name)
    return f"{project_slug}.{package_slug}"
