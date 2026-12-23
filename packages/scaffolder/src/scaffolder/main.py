# SPDX-FileCopyrightText: 2026 Artur Lissin
#
# SPDX-License-Identifier: Unlicense

"""Scaffolder CLI - generate INITpy-based projects."""

import os
import random
import sys
from pathlib import Path

from reuse.project import LICENSE_MAP
from shared_utils.core.names import sanitize_package_name

from scaffolder.scaffold.core import ScaffoldArgs, display_path, run
from scaffolder.scaffold.licenses import license_copyright_flags


def _prompt_yes_no(prompt: str, /) -> bool:
    """Prompt until y or n is entered; empty input counts as yes."""
    while True:
        raw = input(prompt).strip()
        if raw == "":
            return True
        normalized = raw.lower()
        if normalized in ("y", "yes"):
            return True
        if normalized in ("n", "no"):
            return False
        print("❌ Please answer y or n", file=sys.stderr)


def _prompt_project_name(output_dir: str, /) -> str:
    """Prompt for a project name inside output_dir that is not taken.

    Names that would escape the output directory are rejected up front; the
    ``exists`` check alone cannot do this because Windows resolves ``..``
    components lexically even when the parent directory does not exist.
    """
    output_dir_path = Path(output_dir)
    while True:
        project_name = input("Project name: ").strip()
        if len(project_name) < 3:
            print("❌ Must be at least 3 characters", file=sys.stderr)
            continue
        target = output_dir_path / project_name
        if target.resolve().parent != output_dir_path.resolve():
            print("❌ Project name escapes the output directory", file=sys.stderr)
            continue
        if target.exists():
            print(f"❌ '{project_name}' already exists in {output_dir}", file=sys.stderr)
            continue
        return project_name


def _prompt_non_empty(prompt: str, /) -> str:
    """Prompt until a non-empty value is entered."""
    while True:
        value = input(prompt).strip()
        if value:
            return value
        print("❌ Cannot be empty", file=sys.stderr)


def _prompt_output_dir() -> str:
    """Use SCAF_OUTPUT_DIR when set, else prompt for an output directory."""
    env_output = (os.environ.get("SCAF_OUTPUT_DIR") or "").strip()
    if env_output:
        return env_output
    return _prompt_non_empty("Output directory: ")


def _prompt_package_name(project_name: str, use_monorepo: bool, /) -> str:
    """Prompt for a package name, required only in a monorepo layout.

    A Python-only project is its own package, so the project name is used
    without prompting. In a monorepo the package sits under the root project,
    so the name is required, must differ from the project name and must not
    collide with the reserved ``docs`` subpackage.
    """
    if not use_monorepo:
        return project_name
    project = sanitize_package_name(project_name)
    while True:
        raw = input("Package name: ").strip()
        if not raw:
            print("❌ Package name is required for a monorepo", file=sys.stderr)
            continue
        if sanitize_package_name(raw) == project:
            print("❌ Package name must differ from the project name", file=sys.stderr)
            continue
        if sanitize_package_name(raw) == "docs":
            print("❌ Package name 'docs' is reserved", file=sys.stderr)
            continue
        return raw


def _prompt_license() -> str:
    """Prompt until a valid SPDX license is selected."""
    examples = random.sample(list(LICENSE_MAP.keys()), 6)
    print(f"\nAvailable licenses: {', '.join(examples)}, and more")
    while True:
        license_name = input("License: ").strip()
        if license_name in LICENSE_MAP:
            return license_name
        new_examples = random.sample(list(LICENSE_MAP.keys()), 6)
        print(f"❌ Invalid. Examples: {', '.join(new_examples)}", file=sys.stderr)


def run_cli() -> None:
    """Interactive CLI entry point."""
    print("📦 INITpy Project Scaffolder")
    print("─" * 40)

    output_dir = _prompt_output_dir()
    project_name = _prompt_project_name(output_dir)
    project_description = _prompt_non_empty("Project description: ")
    author_name = _prompt_non_empty("Author name: ")
    author_email = _prompt_non_empty("Author email: ")
    license_name = _prompt_license()
    needs_copyright, needs_year = license_copyright_flags(license_name)
    use_reuse = _prompt_yes_no("Use reuse tooling? [Y/n] ")
    copyright_holder = author_name
    if needs_copyright or use_reuse:
        copyright_holder = _prompt_non_empty("Copyright holder: ")
    use_monorepo = _prompt_yes_no("Use monorepo layout? [Y/n] ")
    if use_monorepo:
        use_docs = _prompt_yes_no("Include docs subpackage? [Y/n] ")
    else:
        use_docs = False
        print("Python-only layout: docs and node tooling dropped")
    package_name = _prompt_package_name(project_name, use_monorepo)

    try:
        result = run(
            ScaffoldArgs(
                project_name=project_name,
                output_dir=output_dir,
                author_name=author_name,
                author_email=author_email,
                license_name=license_name,
                description=project_description,
                copyright=copyright_holder,
                use_reuse=use_reuse,
                use_docs=use_docs,
                use_monorepo=use_monorepo,
                package_name=package_name,
                use_copyright=needs_copyright,
                use_year=needs_year,
            )
        )
        print(f"\n✅ '{project_name}' → {display_path(result.absolute())}")
    except Exception as exc:
        print(f"❌ {exc}", file=sys.stderr)
        raise


if __name__ == "__main__":
    run_cli()
