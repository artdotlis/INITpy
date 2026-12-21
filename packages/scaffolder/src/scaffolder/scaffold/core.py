# SPDX-FileCopyrightText: 2026 Artur Lissin
#
# SPDX-License-Identifier: Unlicense

"""Core scaffold orchestration and CLI."""

import os
import re
import shutil
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from scaffolder.scaffold.config import correct_core_project
from scaffolder.scaffold.docs import amend_docs, remove_docs
from scaffolder.scaffold.env import update_envs
from scaffolder.scaffold.licenses import configure_licenses
from scaffolder.scaffold.package import create_package
from scaffolder.scaffold.skeleton import clean_root_md
from scaffolder.scaffold.skeleton import remove_node_tooling
from scaffolder.scaffold.skeleton import remove_packages
from scaffolder.scaffold.skeleton import remove_prod_docker
from scaffolder.scaffold.skeleton import remove_projects_output_folder
from scaffolder.scaffold.skeleton import write_package_files
from scaffolder.scaffold.tests import update_tests
from shared_utils.core.constants import VERSION
from shared_utils.core.names import dotted_package_name
from shared_utils.core.names import package_env_file
from shared_utils.core.names import package_env_var
from shared_utils.core.names import sanitize_package_name
from shared_utils.core.names import sanitize_package_name_dep_group
from shared_utils.core.names import scoped_package_name
from shared_utils.licenses.reuse_remove import remove_reuse
from shared_utils.licenses.spdx import strip_spdx_headers
from shared_utils.repo.git import clone_git
from shared_utils.repo.git import init_and_commit
from shared_utils.repo.git import reset_git
from shared_utils.repo.just import lock_project


_SHELL_UNSAFE = re.compile(r"""["'`$\\\r\n]""")
"""Characters that break a double-quoted shell assignment in ``package.env``."""


def clone_ref() -> str:
    """Return the INITpy ref to clone.

    Uses ``SCAF_REF`` when set (any branch or tag), else the release tag
    ``v{VERSION}``.
    """
    ref = os.environ.get("SCAF_REF")
    return ref if ref else f"v{VERSION}"


def display_path(path: Path) -> Path:
    """Translate a container path to the host folder it is mounted from.

    Returns ``path`` unchanged unless both ``SCAF_HOST_DIR`` (host folder) and
    ``SCAF_OUTPUT_DIR`` (in-container mount point) are set.
    """
    host_dir = (os.environ.get("SCAF_HOST_DIR") or "").strip()
    container_dir = (os.environ.get("SCAF_OUTPUT_DIR") or "").strip()
    if not host_dir or not container_dir:
        return path
    try:
        relative = path.relative_to(container_dir)
    except ValueError:
        return path
    return Path(host_dir) / relative


@dataclass(slots=True, frozen=True)
class ScaffoldArgs:
    """Bundle of user-provided scaffold options."""

    project_name: str
    """New project name."""
    output_dir: str
    """Destination for the generated project."""
    author_name: str
    """Author / copyright holder name."""
    author_email: str
    """Author contact email."""
    license_name: str
    """SPDX license identifier for the project."""
    description: str
    """One-line project description."""
    copyright: str
    """Full copyright owner string."""
    use_reuse: bool
    """Whether to keep the REUSE tooling."""
    use_docs: bool
    """Whether to keep the docs (VitePress) subpackage."""
    use_monorepo: bool
    """Whether to keep the uv workspace (``packages/``) layout."""
    package_name: str | None = None
    """Package name; when None it is derived from the project name."""
    use_copyright: bool = False
    """Whether the license text carries a copyright-holder placeholder."""
    use_year: bool = False
    """Whether the license text carries a year placeholder."""


def _resolve_output_path(output_dir: str, project_name: str, copyright: str, /) -> Path:
    """Validate the target location and return the output path.

    Args:
        output_dir: Destination directory entered by the user.
        project_name: New project name entered by the user.
        copyright: Copyright holder string.

    Returns:
        Path the new project is scaffolded into.

    Raises:
        ValueError: If the copyright holder contains shell-unsafe
            characters or the project name escapes the output directory.
        FileExistsError: If the target path holds data already.
    """
    if _SHELL_UNSAFE.search(copyright):
        raise ValueError(
            "copyright holder must not contain quotes, dollar signs, "
            "backticks, backslashes, or newlines"
        )
    output_dir_path = Path(output_dir)
    output_path = output_dir_path / project_name
    if output_path.resolve().parent != output_dir_path.resolve():
        raise ValueError(f"project name escapes output directory: {project_name!r}")
    if output_path.is_dir():
        if any(output_path.iterdir()):
            raise FileExistsError(f"target directory not empty: {output_path}")
    elif output_path.exists():
        raise FileExistsError(f"target path is not a directory: {output_path}")
    return output_path


def run(args: ScaffoldArgs) -> Path:
    """Run the scaffold steps in order and return the project path.

    On failure the partially created output directory is removed before
    the error propagates.

    Args:
        args: Bundled scaffold options.

    Returns:
        Path to the created project directory.
    """
    project_name = args.project_name
    license_name = args.license_name
    copyright = args.copyright
    use_reuse = args.use_reuse
    use_monorepo = args.use_monorepo
    use_docs = args.use_docs and use_monorepo
    if (use_reuse or args.use_copyright) and not copyright.strip():
        raise ValueError(
            "copyright holder is required for the reuse tooling or a "
            "license with copyright placeholders"
        )
    output_path = _resolve_output_path(args.output_dir, project_name, copyright)
    package_name = sanitize_package_name(args.package_name or project_name)
    if use_monorepo and package_name == "docs":
        raise ValueError("package name 'docs' is reserved for the docs subpackage")
    dep_name = sanitize_package_name_dep_group(package_name)
    now = datetime.now()
    year = now.year

    package_dist_name = (
        dotted_package_name(project_name, package_name) if use_monorepo else package_name
    )
    package_ctx = {
        "package_name": package_name,
        "package_dist_name": package_dist_name,
        "version": f"{year}.{now.month:02d}.0",
        "description": args.description,
        "author_name": args.author_name,
        "author_email": args.author_email,
        "copyright_holder": copyright,
        "year": year,
    }
    root_ctx = {
        **package_ctx,
        "project_name": project_name,
        "project_slug": sanitize_package_name_dep_group(project_name),
        "dep_name": dep_name,
        "docs_package_name": scoped_package_name(project_name, "docs"),
        "license": license_name,
        "package_env_var": package_env_var(package_name),
        "package_env_file": package_env_file(package_name),
        "use_reuse": use_reuse,
        "use_docs": use_docs,
        "use_monorepo": use_monorepo,
        "use_copyright": args.use_copyright,
        "use_year": args.use_year,
    }

    output_path.mkdir(parents=True, exist_ok=True)
    try:
        ref = clone_ref()
        print(f"[scaffolder] cloning INITpy at {ref} ...")
        clone_git(output_path, "https://github.com/artdotlis/INITpy.git", ref)

        reset_git(output_path)

        print("[scaffolder] removing template PROJECTS folder ...")
        remove_projects_output_folder(output_path)

        print(f"[scaffolder] creating package {package_name} ...")
        if use_monorepo:
            create_package(output_path, package_name, package_ctx)
        else:
            print("[scaffolder] removing monorepo packages ...")
            remove_docs(output_path)
            remove_packages(output_path)

        print("[scaffolder] writing package files ...")
        write_package_files(output_path, package_name, use_monorepo=use_monorepo)

        if use_docs:
            print("[scaffolder] amending docs ...")
            amend_docs(output_path, root_ctx)
        else:
            print("[scaffolder] skipping docs (requested removal) ...")

        print("[scaffolder] updating env vars ...")
        update_envs(output_path, root_ctx)

        print("[scaffolder] wiring tests ...")
        update_tests(output_path, root_ctx)

        print("[scaffolder] cleaning README and CHANGELOG ...")
        clean_root_md(output_path, project_name)

        print("[scaffolder] configuring project ...")
        correct_core_project(output_path, root_ctx)

        print("[scaffolder] stripping SPDX headers ...")
        strip_spdx_headers(
            output_path,
            keep=("bin/lint/licenses.sh", "bin/install/wrap.sh") if use_reuse else (),
        )

        print("[scaffolder] configuring licenses ...")
        configure_licenses(
            output_path,
            license_name,
            copyright_holder=copyright,
            year=year,
            use_reuse=use_reuse,
        )

        print("[scaffolder] removing production docker ...")
        remove_prod_docker(output_path)

        if not use_monorepo:
            print("[scaffolder] removing node tooling ...")
            remove_node_tooling(output_path)

        if not use_reuse:
            print("[scaffolder] removing reuse tooling ...")
            remove_reuse(output_path)

        if not use_docs and use_monorepo:
            print("[scaffolder] removing docs subpackage ...")
            remove_docs(output_path)

        print("[scaffolder] locking dependencies (may take a while) ...")
        lock_project(output_path)

        print("[scaffolder] committing generated project ...")
        init_and_commit(output_path, args.author_name, args.author_email)
    except Exception:
        shutil.rmtree(output_path, ignore_errors=True)
        raise

    print(f"[scaffolder] done: {display_path(output_path)}")
    return output_path
