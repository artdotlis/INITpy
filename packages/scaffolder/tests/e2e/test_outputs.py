# SPDX-FileCopyrightText: 2026 Artur Lissin
#
# SPDX-License-Identifier: Unlicense

"""End-to-end tests: run the whole pipeline for every output variant.

The template clone is fed from this repository (``git archive``) and the two
network/install steps are stubbed, so every other step runs for real.
"""

import json
import shutil
import subprocess
import tomllib
from collections.abc import Callable
from collections.abc import Iterator
from datetime import datetime
from pathlib import Path
from unittest.mock import patch

import pytest
from scaffolder.scaffold.core import ScaffoldArgs
from scaffolder.scaffold.core import run

_REPO_ROOT = Path(__file__).resolve().parents[4]
_PROJECT = "My Project"
_PKG = "my_project"
_PKG_MONO = "my_package"

_VARIANTS = [
    (monorepo, docs, reuse)
    for monorepo in (True, False)
    for docs in (True, False)
    for reuse in (True, False)
]


def _fake_clone(path: Path, template_url: str, ref: str, /) -> None:
    """Unpack the repo tree instead of cloning it (no network)."""
    del template_url, ref
    path = Path(path)
    if path.exists():
        shutil.rmtree(path)
    path.mkdir(parents=True)
    archive = subprocess.run(  # noqa: S603
        [shutil.which("git") or "git", "archive", "HEAD"],
        cwd=_REPO_ROOT,
        check=True,
        capture_output=True,
    ).stdout
    subprocess.run(  # noqa: S603
        [shutil.which("tar") or "tar", "-x", "-C", str(path)],
        input=archive,
        check=True,
    )
    (path / ".git").mkdir()


def _fake_license_file(path: Path, license_name: str, /) -> None:
    """Write a dummy license instead of downloading it (no network)."""
    Path(path).write_text(f"{license_name} license text\n", encoding="utf-8")


def _fake_lock(path: Path, /) -> None:
    """Skip ``uv lock`` / ``pnpm install`` (no network, no installs)."""
    del path


@pytest.fixture
def scaffold(
    tmp_path: Path,
) -> Iterator[Callable[..., Path]]:
    """Return a callable that runs the full pipeline for one variant."""
    out_dir = tmp_path / "out"
    out_dir.mkdir()

    def _make(
        *, use_monorepo: bool = True, use_docs: bool = True, use_reuse: bool = True
    ) -> Path:
        args = ScaffoldArgs(
            project_name=_PROJECT,
            output_dir=str(out_dir),
            author_name="Ann",
            author_email="ann@example.com",
            license_name="MIT",
            description="A demo",
            copyright="2026 Ann",
            use_reuse=use_reuse,
            use_docs=use_docs,
            use_monorepo=use_monorepo,
            package_name=("My Package" if use_monorepo else None),
            use_copyright=True,
            use_year=True,
        )
        return run(args)

    with (
        patch("scaffolder.scaffold.core.clone_git", _fake_clone),
        patch("scaffolder.scaffold.core.lock_project", _fake_lock),
        patch("scaffolder.scaffold.licenses.write_license", _fake_license_file),
    ):
        yield _make


class TestAllVariants:
    """One test per (monorepo, docs, reuse) output variant."""

    @pytest.mark.parametrize(("use_monorepo", "use_docs", "use_reuse"), _VARIANTS)
    def test_output(
        self,
        scaffold: Callable[..., Path],
        use_monorepo: bool,
        use_docs: bool,
        use_reuse: bool,
    ) -> None:
        """Generate the project and check the simple output expectations."""
        path = scaffold(use_monorepo=use_monorepo, use_docs=use_docs, use_reuse=use_reuse)
        pkg = _PKG_MONO if use_monorepo else _PKG
        pkg_dir = path / "packages" / pkg if use_monorepo else path

        assert path.is_dir()
        assert (path / ".git").is_dir()
        assert _PROJECT in (path / "README.md").read_text(encoding="utf-8")
        assert (path / "LICENSE").is_file()
        assert (path / "LICENSE").read_text(encoding="utf-8") != ""
        assert (path / "pyproject.toml").is_file()
        assert not (path / "PROJECTS").exists()
        assert (path / "docker-compose.yml").is_file()
        assert not (path / "configs" / "docker" / "prod.Dockerfile").exists()

        assert (pkg_dir / "src" / pkg / "main.py").is_file()
        assert (pkg_dir / "src" / pkg / "py.typed").is_file()
        assert (pkg_dir / "tests" / "unit" / f"test_{pkg}.py").is_file()

        assert (path / "packages").is_dir() is use_monorepo
        assert (path / "package.json").is_file() is use_monorepo
        assert not (path / "packages" / "scaffolder").exists()
        assert not (path / "packages" / "shared_utils").exists()

        assert (path / "packages" / "docs").is_dir() is (use_monorepo and use_docs)
        docs_yml = path / ".github" / "workflows" / "docs.yml"
        assert docs_yml.is_file() is (use_monorepo and use_docs)

        assert (path / "LICENSES").is_dir() is use_reuse

        assert "COPYRIGHT=" in (path / "package.env").read_text(encoding="utf-8")
        licenses_sh = (path / "bin" / "lint" / "licenses.sh").read_text(encoding="utf-8")
        assert "LICENSE does not contain COPYRIGHT" in licenses_sh
        assert "LICENSE does not contain the copyright year" in licenses_sh

        # REUSE-IgnoreStart
        for script in ("bin/lint/licenses.sh", "bin/install/wrap.sh"):
            text = (path / script).read_text(encoding="utf-8")
            head = "\n".join(text.splitlines()[:6])
            if use_reuse:
                assert "SPDX-FileCopyrightText:" in head
                assert "Ann" in head
                assert "SPDX-License-Identifier: MIT" in head
            else:
                assert "SPDX-FileCopyrightText:" not in text
        # REUSE-IgnoreEnd

    @pytest.mark.parametrize(("use_monorepo", "use_docs", "use_reuse"), _VARIANTS)
    def test_root_project_name(
        self,
        scaffold: Callable[..., Path],
        use_monorepo: bool,
        use_docs: bool,
        use_reuse: bool,
    ) -> None:
        """Name the root project after the package, or the project in a monorepo."""
        path = scaffold(use_monorepo=use_monorepo, use_docs=use_docs, use_reuse=use_reuse)
        text = (path / "pyproject.toml").read_text(encoding="utf-8")
        pyproject = tomllib.loads(text)
        assert pyproject["project"]["name"] == ("my-project" if use_monorepo else _PKG)
        assert pyproject["project"]["description"] == "A demo"
        assert pyproject["project"]["license"] == "MIT"
        assert ("[tool.uv.workspace]" in text) is use_monorepo
        assert f"package = {'false' if use_monorepo else 'true'}" in text

    @pytest.mark.parametrize(("use_monorepo", "use_docs", "use_reuse"), _VARIANTS)
    def test_package_file_matches_project(
        self,
        scaffold: Callable[..., Path],
        use_monorepo: bool,
        use_docs: bool,
        use_reuse: bool,
    ) -> None:
        """Point the package pyproject at the generated package."""
        path = scaffold(use_monorepo=use_monorepo, use_docs=use_docs, use_reuse=use_reuse)
        pkg = _PKG_MONO if use_monorepo else _PKG
        pkg_dir = path / "packages" / pkg if use_monorepo else path
        pyproject = tomllib.loads(
            (pkg_dir / "pyproject.toml").read_text(encoding="utf-8")
        )
        expected = "my-project.my_package" if use_monorepo else pkg
        assert pyproject["project"]["name"] == expected
        assert pyproject["project"]["version"] == (
            f"{datetime.now().year}.{datetime.now().month:02d}.0"
        )
        assert pyproject["project"]["description"] == "A demo"

    @pytest.mark.parametrize(("use_monorepo", "use_docs", "use_reuse"), _VARIANTS)
    def test_scoped_package_manifests(
        self,
        scaffold: Callable[..., Path],
        use_monorepo: bool,
        use_docs: bool,
        use_reuse: bool,
    ) -> None:
        """Only npm packages carry a manifest; its name is scoped."""
        path = scaffold(use_monorepo=use_monorepo, use_docs=use_docs, use_reuse=use_reuse)
        py_pkg = path / "packages" / (_PKG_MONO if use_monorepo else _PKG)
        assert not (py_pkg / "package.json").exists()
        docs_manifest = path / "packages" / "docs" / "package.json"
        if not (use_monorepo and use_docs):
            assert not docs_manifest.exists()
            return
        manifest = json.loads(docs_manifest.read_text())
        assert manifest["name"] == "@my-project/docs"
        assert manifest["private"] is True

    @pytest.mark.parametrize(("use_monorepo", "use_docs", "use_reuse"), _VARIANTS)
    def test_shell_scripts_parse(
        self,
        scaffold: Callable[..., Path],
        use_monorepo: bool,
        use_docs: bool,
        use_reuse: bool,
    ) -> None:
        """Every generated shell script parses (catches unclosed loops/conditionals)."""
        path = scaffold(use_monorepo=use_monorepo, use_docs=use_docs, use_reuse=use_reuse)
        shell = shutil.which("bash") or "/bin/bash"
        for script in sorted(path.rglob("*.sh")):
            result = subprocess.run(  # noqa: S603
                [shell, "-n", str(script)],
                capture_output=True,
                text=True,
            )
            assert result.returncode == 0, (
                f"bash -n failed for {script.relative_to(path)}: {result.stderr.strip()}"
            )


class TestFailingInput:
    """One test for the failure output."""

    def test_unknown_license_raises(
        self, tmp_path: Path, scaffold: Callable[..., Path]
    ) -> None:
        """Fail loudly instead of producing a project with an unknown license."""
        del scaffold
        out_dir = tmp_path / "bad"
        out_dir.mkdir()
        args = ScaffoldArgs(
            project_name=_PROJECT,
            output_dir=str(out_dir),
            author_name="Ann",
            author_email="ann@example.com",
            license_name="NotALicense",
            description="A demo",
            copyright="2026 Ann",
            use_reuse=True,
            use_docs=True,
            use_monorepo=True,
        )
        with (
            patch("scaffolder.scaffold.core.clone_git", _fake_clone),
            patch("scaffolder.scaffold.core.lock_project", _fake_lock),
            pytest.raises(ValueError, match="Unknown SPDX license"),
        ):
            run(args)
