# SPDX-FileCopyrightText: 2026 Artur Lissin
#
# SPDX-License-Identifier: Unlicense

"""Git-related utilities."""

import shutil
import subprocess
from pathlib import Path


def _git() -> str:
    """Return the absolute path of the ``git`` executable."""
    return shutil.which("git") or "git"


def _run(op: str, args: list[str], cwd: Path | None = None, /) -> None:
    """Run a git command with list args and no shell.

    Args:
        op: Git subcommand named in the error message.
        args: Full argument list, including the git executable.
        cwd: Working directory for the command.

    Raises:
        RuntimeError: If the command fails, carrying git's stderr.
    """
    try:
        subprocess.run(args, cwd=cwd, check=True, capture_output=True)  # noqa: S603
    except subprocess.CalledProcessError as exc:
        detail = (exc.stderr or b"").decode(errors="replace").strip()
        raise RuntimeError(f"git {op} failed: {detail}") from exc


def clone_git(path: Path, template_url: str, ref: str = "dev", /) -> None:
    """Clone `template_url` into `path` from the given `ref` (branch or tag).

    Args:
        path: Destination directory for the clone.
        template_url: Git repository URL to clone.
        ref: Branch or tag to clone. Defaults to ``dev``.
    """
    if path.exists():
        shutil.rmtree(path)
    path.mkdir(parents=True, exist_ok=True)

    _run("clone", [_git(), "clone", "--branch", ref, template_url, str(path)])


def reset_git(path: Path, /) -> None:
    """Remove the ``.git`` metadata directory from `path`.

    Args:
        path: The project directory to reset.

    Raises:
        FileNotFoundError: If the ``.git`` directory is absent.
    """
    git_dir = path / ".git"
    if not git_dir.is_dir():
        raise FileNotFoundError(f".git directory missing: {git_dir}")
    shutil.rmtree(git_dir)


def init_and_commit(path: Path, author_name: str, author_email: str, /) -> None:
    """Initialize a git repository in `path` and make the initial commit.

    Args:
        path: The project directory to commit.
        author_name: Name for the commit author.
        author_email: Email for the commit author.
    """
    _run("init", [_git(), "init", "--initial-branch=main"], path)
    _run("add", [_git(), "add", "."], path)
    _run(
        "commit",
        [
            _git(),
            "-c",
            f"user.name={author_name}",
            "-c",
            f"user.email={author_email}",
            "commit",
            "-m",
            "init",
            "--no-verify",
        ],
        path,
    )
