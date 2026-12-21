# SPDX-FileCopyrightText: 2026 Artur Lissin
#
# SPDX-License-Identifier: Unlicense

"""Unit tests for scaffolder.scaffold.core."""

from datetime import datetime
from pathlib import Path
from unittest.mock import MagicMock
from unittest.mock import patch

import pytest
from scaffolder.scaffold.core import ScaffoldArgs, clone_ref, display_path, run
from shared_utils.core.constants import VERSION

pytest_plugins = ("tests.fixture.mock", "tests.fixture.template")


def _args(tmp_path: Path, **overrides: object) -> ScaffoldArgs:
    """Build scaffold args pointing at tmp_path."""
    kwargs: dict[str, object] = {
        "project_name": "My Project",
        "output_dir": str(tmp_path),
        "author_name": "Ann",
        "author_email": "ann@example.com",
        "license_name": "MIT",
        "description": "A demo",
        "copyright": "2026 Ann",
        "use_reuse": True,
        "use_docs": True,
        "use_monorepo": True,
        "use_copyright": True,
        "use_year": True,
        "package_name": "my_project",
    }
    kwargs.update(overrides)
    return ScaffoldArgs(**kwargs)  # type: ignore[arg-type]


class TestDisplayPath:
    """Tests for showing the host folder behind the container mount."""

    def test_maps_container_path_to_host_dir(self) -> None:
        """Replace the mount point with the host folder it comes from."""
        env = {"SCAF_OUTPUT_DIR": "/scaf", "SCAF_HOST_DIR": "/host/projects"}
        with patch.dict("os.environ", env, clear=True):
            assert display_path(Path("/scaf/proj")) == Path("/host/projects/proj")

    def test_keeps_path_without_host_dir(self) -> None:
        """Leave the path alone when no host folder is known."""
        with patch.dict("os.environ", {"SCAF_OUTPUT_DIR": "/scaf"}, clear=True):
            assert display_path(Path("/scaf/proj")) == Path("/scaf/proj")

    def test_keeps_path_outside_mount(self) -> None:
        """Leave paths outside the mount point alone."""
        env = {"SCAF_OUTPUT_DIR": "/scaf", "SCAF_HOST_DIR": "/host/projects"}
        with patch.dict("os.environ", env, clear=True):
            assert display_path(Path("/elsewhere/proj")) == Path("/elsewhere/proj")


class TestCloneRef:
    """Tests for the cloned INITpy ref selection."""

    def test_defaults_to_version_tag(self) -> None:
        """Clone the tag matching the release version by default."""
        with patch.dict("os.environ", {}, clear=True):
            assert clone_ref() == f"v{VERSION}"

    def test_ref_env_clones_defined_branch(self) -> None:
        """Clone the ref named by SCAF_REF when set."""
        with patch.dict("os.environ", {"SCAF_REF": "release/1.2"}, clear=True):
            assert clone_ref() == "release/1.2"


class TestRun:
    """Tests for the run() orchestration."""

    @pytest.mark.parametrize("pre_existing", [False, True])
    def test_creates_and_returns_output_path(
        self,
        tmp_path: Path,
        pipeline: tuple[dict[str, MagicMock], list[str]],
        pre_existing: bool,
    ) -> None:
        """Create the output directory, or reuse one that already exists."""
        if pre_existing:
            (tmp_path / "My Project").mkdir()
        result = run(_args(tmp_path))
        assert result == tmp_path / "My Project"
        assert result.is_dir()
        mocks, _ = pipeline
        mocks["clone_git"].assert_called_once()

    def test_rejects_project_name_that_escapes_output_dir(
        self, tmp_path: Path, pipeline: tuple[dict[str, MagicMock], list[str]]
    ) -> None:
        """Refuse a project name that would escape the output directory."""
        del pipeline
        with pytest.raises(ValueError, match="escapes output directory"):
            run(_args(tmp_path, project_name="../../escape"))

    def test_refuses_non_empty_output_path(
        self, tmp_path: Path, pipeline: tuple[dict[str, MagicMock], list[str]]
    ) -> None:
        """Raise instead of wiping an existing non-empty directory."""
        del pipeline
        target = tmp_path / "My Project"
        target.mkdir()
        (target / "keep.txt").write_text("data")
        with pytest.raises(FileExistsError, match="target directory not empty"):
            run(_args(tmp_path))
        assert (target / "keep.txt").read_text() == "data"

    def test_refuses_file_output_path(
        self, tmp_path: Path, pipeline: tuple[dict[str, MagicMock], list[str]]
    ) -> None:
        """Raise instead of touching an existing file at the target path."""
        del pipeline
        target = tmp_path / "My Project"
        target.write_text("data")
        with pytest.raises(FileExistsError, match="not a directory"):
            run(_args(tmp_path))
        assert target.read_text() == "data"

    def test_failure_keeps_existing_dir_on_validation_error(
        self, tmp_path: Path, pipeline: tuple[dict[str, MagicMock], list[str]]
    ) -> None:
        """Never delete a pre-existing target when validation fails first."""
        del pipeline
        target = tmp_path / "My Project"
        target.mkdir()
        (target / "keep.txt").write_text("data")
        with pytest.raises(ValueError, match="copyright holder"):
            run(_args(tmp_path, copyright='bad"quote'))
        assert (target / "keep.txt").read_text() == "data"

    @pytest.mark.parametrize(
        ("use_reuse", "use_copyright", "copyright"),
        [
            pytest.param(True, False, "  ", id="reuse-empty"),
            pytest.param(False, True, "", id="placeholder-empty"),
        ],
    )
    def test_rejects_empty_copyright_when_required(
        self,
        tmp_path: Path,
        pipeline: tuple[dict[str, MagicMock], list[str]],
        use_reuse: bool,
        use_copyright: bool,
        copyright: str,
    ) -> None:
        """Refuse an empty copyright holder when a header or license needs it."""
        del pipeline
        with pytest.raises(ValueError, match="copyright holder is required"):
            run(
                _args(
                    tmp_path,
                    copyright=copyright,
                    use_reuse=use_reuse,
                    use_copyright=use_copyright,
                )
            )
        assert not (tmp_path / "My Project").exists()

    def test_failure_removes_partial_output(
        self, tmp_path: Path, pipeline: tuple[dict[str, MagicMock], list[str]]
    ) -> None:
        """Remove the partially scaffolded output directory on failure."""
        mocks, _ = pipeline
        mocks["clone_git"].side_effect = RuntimeError("boom")
        with pytest.raises(RuntimeError, match="boom"):
            run(_args(tmp_path))
        assert not (tmp_path / "My Project").exists()

    def test_rejects_reserved_docs_package_name(
        self, tmp_path: Path, pipeline: tuple[dict[str, MagicMock], list[str]]
    ) -> None:
        """Refuse a monorepo package name that collides with the docs subpackage."""
        del pipeline
        with pytest.raises(ValueError, match="reserved for the docs subpackage"):
            run(_args(tmp_path, package_name="docs"))
        assert not (tmp_path / "My Project").exists()

    def test_allows_docs_package_name_in_flat_layout(
        self, tmp_path: Path, pipeline: tuple[dict[str, MagicMock], list[str]]
    ) -> None:
        """A python-only project may use the name docs; no subpackage collides."""
        mocks, _ = pipeline
        run(_args(tmp_path, package_name="docs", use_monorepo=False))
        assert mocks["write_package_files"].call_args.args[1] == "docs"

    def test_clones_template_at_ref(
        self, tmp_path: Path, pipeline: tuple[dict[str, MagicMock], list[str]]
    ) -> None:
        """Clone INITpy at the computed ref into the output path."""
        mocks, _ = pipeline
        result = run(_args(tmp_path))
        mocks["clone_git"].assert_called_once_with(
            result, "https://github.com/artdotlis/INITpy.git", clone_ref()
        )

    def test_derives_package_name(
        self, tmp_path: Path, pipeline: tuple[dict[str, MagicMock], list[str]]
    ) -> None:
        """Sanitize the project name into the package and dep-group names."""
        mocks, _ = pipeline
        run(_args(tmp_path, package_name=None))
        assert mocks["create_package"].call_args.args[1] == "my_project"
        pkg_ctx = mocks["create_package"].call_args.args[2]
        assert pkg_ctx["package_name"] == "my_project"
        assert pkg_ctx["version"] == f"{datetime.now().year}.{datetime.now().month:02d}.0"
        root_ctx = mocks["correct_core_project"].call_args.args[1]
        assert root_ctx["project_name"] == "My Project"
        assert root_ctx["project_slug"] == "my-project"
        assert root_ctx["dep_name"] == "my-project"

    def test_passes_metadata_to_collaborators(
        self, tmp_path: Path, pipeline: tuple[dict[str, MagicMock], list[str]]
    ) -> None:
        """Pass license and author data to their handlers."""
        mocks, _ = pipeline
        result = run(_args(tmp_path))
        mocks["configure_licenses"].assert_called_once_with(
            result,
            "MIT",
            copyright_holder="2026 Ann",
            year=datetime.now().year,
            use_reuse=True,
        )
        mocks["init_and_commit"].assert_called_once_with(result, "Ann", "ann@example.com")

    def test_runs_steps_in_order(
        self, tmp_path: Path, pipeline: tuple[dict[str, MagicMock], list[str]]
    ) -> None:
        """Run the steps in the documented order (docs and reuse kept)."""
        _, order = pipeline
        run(_args(tmp_path))
        assert order == [
            "clone_git",
            "reset_git",
            "remove_projects_output_folder",
            "create_package",
            "write_package_files",
            "amend_docs",
            "update_envs",
            "update_tests",
            "clean_root_md",
            "correct_core_project",
            "strip_spdx_headers",
            "configure_licenses",
            "remove_prod_docker",
            "lock_project",
            "init_and_commit",
        ]

    def test_keeps_docs_and_reuse_when_requested(
        self, tmp_path: Path, pipeline: tuple[dict[str, MagicMock], list[str]]
    ) -> None:
        """Keep the docs subpackage and reuse tooling when requested."""
        mocks, _ = pipeline
        run(_args(tmp_path, use_docs=True, use_reuse=True))
        mocks["amend_docs"].assert_called_once()
        mocks["remove_docs"].assert_not_called()
        mocks["remove_reuse"].assert_not_called()

    def test_removes_docs_and_reuse_when_declined(
        self, tmp_path: Path, pipeline: tuple[dict[str, MagicMock], list[str]]
    ) -> None:
        """Drop the docs subpackage and reuse tooling when declined."""
        mocks, order = pipeline
        result = run(_args(tmp_path, use_docs=False, use_reuse=False))
        mocks["remove_docs"].assert_called_once_with(result)
        mocks["remove_reuse"].assert_called_once_with(result)
        mocks["amend_docs"].assert_not_called()
        assert order == [
            "clone_git",
            "reset_git",
            "remove_projects_output_folder",
            "create_package",
            "write_package_files",
            "update_envs",
            "update_tests",
            "clean_root_md",
            "correct_core_project",
            "strip_spdx_headers",
            "configure_licenses",
            "remove_prod_docker",
            "remove_reuse",
            "remove_docs",
            "lock_project",
            "init_and_commit",
        ]

    def test_no_monorepo_flattens_and_drops_docs(
        self, tmp_path: Path, pipeline: tuple[dict[str, MagicMock], list[str]]
    ) -> None:
        """Flatten the layout, drop node tooling and force docs off."""
        mocks, order = pipeline
        run(_args(tmp_path, use_monorepo=False, use_docs=True))
        mocks["create_package"].assert_not_called()
        mocks["remove_packages"].assert_called_once()
        mocks["remove_node_tooling"].assert_called_once()
        mocks["amend_docs"].assert_not_called()
        write_kwargs = mocks["write_package_files"].call_args.kwargs
        assert write_kwargs["use_monorepo"] is False
        assert mocks["correct_core_project"].call_args.args[1]["use_monorepo"] is False
        assert order.index("remove_packages") < order.index("write_package_files")
        assert "remove_node_tooling" in order
        assert "remove_docs" in order
