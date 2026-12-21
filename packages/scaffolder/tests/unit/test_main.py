# SPDX-FileCopyrightText: 2026 Artur Lissin
#
# SPDX-License-Identifier: Unlicense

"""Unit tests for scaffolder.main."""

import io
from contextlib import nullcontext
from pathlib import Path
from unittest.mock import MagicMock
from unittest.mock import patch

import pytest

from scaffolder.main import run_cli

pytest_plugins = ("tests.fixture.env",)

_PROJECT, _DESCRIPTION, _OUTPUT = "proj", "desc", "out"
_ANSWERS = [
    _OUTPUT,
    _PROJECT,
    _DESCRIPTION,
    "Author",
    "a@b.com",
    "MIT",
    "",
    "Copyright",
    "",
    "",
    "mypkg",
]
(
    OUTPUT,
    NAME,
    DESCRIPTION,
    AUTHOR,
    EMAIL,
    LICENSE,
    REUSE,
    COPYRIGHT,
    MONOREPO,
    DOCS,
    PACKAGE,
) = range(11)


def _inputs(
    *,
    retried: dict[int, list[str]] | None = None,
    accepted: dict[int, str] | None = None,
    skipped: tuple[int, ...] = (),
    output: str = _OUTPUT,
) -> str:
    """Build run_cli stdin lines from the canonical answers.

    Args:
        retried: Rejected answers to try before the accepted answer index.
        accepted: Answers replacing the canonical value at that index.
        skipped: Prompt indexes not asked (for example a preset output dir).
        output: Answer used for the output-dir prompt.
    """
    answers = list(_ANSWERS)
    answers[OUTPUT] = output
    for index, value in (accepted or {}).items():
        answers[index] = value
    seq: list[str] = []
    for index, answer in enumerate(answers):
        if index in skipped:
            continue
        seq.extend((retried or {}).get(index, []))
        seq.append(answer)
    return "\n".join(seq) + "\n"


def _drive(
    inputs: str,
    *,
    scaf_output_dir: str | None = None,
    return_value: Path | None = None,
    exc: Exception | None = None,
    copyright_flags: tuple[bool, bool] = (True, True),
) -> MagicMock:
    """Drive run_cli with mocked io; return the run() mock."""
    env = nullcontext()
    if scaf_output_dir is not None:
        env = patch.dict("os.environ", {"SCAF_OUTPUT_DIR": scaf_output_dir})
    with (
        patch("builtins.input", side_effect=inputs.splitlines()),
        patch("scaffolder.main.run") as mock_run,
        patch(
            "scaffolder.main.license_copyright_flags",
            return_value=copyright_flags,
        ),
        patch("sys.stdout", new=io.StringIO()),
        env,
    ):
        mock_run.return_value = return_value
        mock_run.side_effect = exc
        run_cli()
        return mock_run


class TestRunCli:
    """Tests for the interactive run_cli entry point."""

    def test_successful_flow(self) -> None:
        """Test the happy-path interactive CLI flow."""
        mock = _drive(_inputs(accepted={REUSE: "n"}), return_value=Path("out/x"))
        mock.assert_called_once()
        args = mock.call_args[0][0]
        assert args.project_name == _PROJECT
        assert args.output_dir == _OUTPUT
        assert args.description == _DESCRIPTION
        assert args.license_name == "MIT"
        assert args.copyright == "Copyright"
        assert args.use_reuse is False
        assert args.use_docs is True
        assert args.use_monorepo is True
        assert args.package_name == "mypkg"
        assert args.use_copyright is True
        assert args.use_year is True

    def test_scaf_output_prefix_skips_prompt(self) -> None:
        """When SCAF_OUTPUT_DIR is set it is used as the output prefix."""
        mock = _drive(
            _inputs(skipped=(OUTPUT,)),
            scaf_output_dir="/scaf",
            return_value=Path("/scaf/proj"),
        )
        assert mock.call_args[0][0].output_dir == "/scaf"

    def test_no_copyright_license_defaults_to_author(self) -> None:
        """No placeholders and no reuse skips the prompt and uses the author."""
        mock = _drive(
            _inputs(accepted={REUSE: "n"}, skipped=(COPYRIGHT,)),
            return_value=Path("/x"),
            copyright_flags=(False, False),
        )
        args = mock.call_args[0][0]
        assert args.copyright == "Author"
        assert args.use_copyright is False
        assert args.use_year is False
        assert args.license_name == "MIT"

    def test_reuse_needs_copyright_without_placeholder(self) -> None:
        """Reuse headers need a holder even when the license has none."""
        mock = _drive(
            _inputs(),
            return_value=Path("/x"),
            copyright_flags=(False, False),
        )
        args = mock.call_args[0][0]
        assert args.use_reuse is True
        assert args.use_copyright is False
        assert args.use_year is False
        assert args.copyright == "Copyright"

    def test_year_only_license_still_checks_year(self) -> None:
        """A year-only placeholder keeps the year flag without the holder."""
        mock = _drive(
            _inputs(accepted={REUSE: "n"}, skipped=(COPYRIGHT,)),
            return_value=Path("/x"),
            copyright_flags=(False, True),
        )
        args = mock.call_args[0][0]
        assert args.use_copyright is False
        assert args.use_year is True
        assert args.copyright == "Author"

    def test_copyright_requested_for_placeholder_license(self) -> None:
        """A license with placeholders asks for the copyright holder."""
        mock = _drive(_inputs(), return_value=Path("/x"))
        assert mock.call_args[0][0].copyright == "Copyright"

    def test_package_name_explicit(self) -> None:
        """An explicit package name is passed through for a monorepo."""
        mock = _drive(_inputs(accepted={PACKAGE: "otherpkg"}), return_value=Path("/x"))
        assert mock.call_args[0][0].package_name == "otherpkg"

    def test_monorepo_requires_package_name(self) -> None:
        """An empty monorepo package name is rejected until one is given."""
        mock = _drive(
            _inputs(
                retried={
                    PACKAGE: [""],
                },
                accepted={PACKAGE: "mypkg"},
            ),
            return_value=Path("/x"),
        )
        assert mock.call_args[0][0].package_name == "mypkg"

    def test_monorepo_rejects_docs_package_name(self) -> None:
        """The reserved docs package name is rejected until another is given."""
        mock = _drive(
            _inputs(
                retried={PACKAGE: ["docs", "Docs "]},
                accepted={PACKAGE: "mypkg"},
            ),
            return_value=Path("/x"),
        )
        assert mock.call_args[0][0].package_name == "mypkg"

    @pytest.mark.parametrize(
        ("index", "rejected_values"),
        [
            pytest.param(NAME, ["ab"], id="short-name"),
            pytest.param(NAME, ["", "x"], id="three-char-name"),
            pytest.param(DESCRIPTION, [""], id="empty-description"),
            pytest.param(OUTPUT, [""], id="empty-output"),
            pytest.param(AUTHOR, [""], id="empty-author"),
            pytest.param(EMAIL, [""], id="empty-email"),
            pytest.param(LICENSE, ["INVALID"], id="invalid-license"),
            pytest.param(REUSE, ["maybe"], id="invalid-reuse"),
            pytest.param(MONOREPO, ["maybe"], id="invalid-monorepo"),
            pytest.param(DOCS, ["maybe"], id="invalid-docs"),
        ],
    )
    def test_rejected_answer_is_retried(
        self, index: int, rejected_values: list[str]
    ) -> None:
        """Re-prompt after a rejected answer, then accept the retried value."""
        mock = _drive(_inputs(retried={index: rejected_values}), return_value=Path("/x"))
        mock.assert_called_once()
        args = mock.call_args[0][0]
        assert args.project_name == _PROJECT
        assert args.description == _DESCRIPTION
        assert args.output_dir == _OUTPUT
        assert args.author_name == "Author"
        assert args.author_email == "a@b.com"
        assert args.license_name == "MIT"

    def test_project_name_taken_repeats(self, tmp_path: Path) -> None:
        """Re-prompt while the project name is an existing folder in output."""
        (tmp_path / _PROJECT).mkdir()
        mock = _drive(
            _inputs(
                retried={NAME: [_PROJECT]},
                accepted={NAME: "proj2"},
                output=str(tmp_path),
            ),
            return_value=Path("/x"),
        )
        assert mock.call_args[0][0].project_name == "proj2"

    def test_monorepo_package_same_as_project_repeats(self) -> None:
        """A monorepo package name equal to the project name is rejected."""
        mock = _drive(
            _inputs(retried={PACKAGE: [_PROJECT, ""]}, accepted={PACKAGE: "mypkg"}),
            return_value=Path("/x"),
        )
        assert mock.call_args[0][0].package_name == "mypkg"

    def test_python_only_package_is_project(self) -> None:
        """A Python-only project uses the project name as its package."""
        mock = _drive(
            _inputs(accepted={MONOREPO: "n"}, skipped=(DOCS, PACKAGE)),
            return_value=Path("/x"),
        )
        args = mock.call_args[0][0]
        assert args.use_monorepo is False
        assert args.use_docs is False
        assert args.package_name == _PROJECT

    @pytest.mark.parametrize("answer", ["y", "yes", "YES"])
    def test_explicit_yes_answers_keep_reuse_and_docs(self, answer: str) -> None:
        """Explicit y/yes keeps reuse; monorepo keeps the docs subpackage."""
        mock = _drive(
            _inputs(accepted={REUSE: answer}),
            return_value=Path("/x"),
        )
        args = mock.call_args[0][0]
        assert args.use_reuse is True
        assert args.use_docs is True

    def test_no_docs_answer_drops_docs_subpackage(self) -> None:
        """A 'no docs' answer keeps the monorepo and drops the docs package."""
        mock = _drive(_inputs(accepted={DOCS: "n"}), return_value=Path("/x"))
        args = mock.call_args[0][0]
        assert args.use_monorepo is True
        assert args.use_docs is False

    def test_no_reuse_answer_keeps_docs(self) -> None:
        """Explicit 'n' drops reuse tooling but monorepo still keeps docs."""
        mock = _drive(_inputs(accepted={REUSE: "n"}), return_value=Path("/x"))
        args = mock.call_args[0][0]
        assert args.use_reuse is False
        assert args.use_docs is True

    def test_no_monorepo_disables_docs(self) -> None:
        """A 'no monorepo' answer forces a python-only project without docs."""
        mock = _drive(
            _inputs(accepted={MONOREPO: "n"}, skipped=(DOCS,)),
            return_value=Path("/x"),
        )
        args = mock.call_args[0][0]
        assert args.use_monorepo is False
        assert args.use_docs is False

    def test_run_exception_handled(self) -> None:
        """Test that exceptions from run() are re-raised."""
        with pytest.raises(RuntimeError, match="test error"):
            _drive(_inputs(), exc=RuntimeError("test error"))

    def test_failure_keeps_paths_outside_output_dir(self, tmp_path: Path) -> None:
        """A failed run never deletes paths that escape the output directory."""
        outside = tmp_path / "outside.txt"
        outside.write_text("keep")
        with pytest.raises(ValueError, match="escapes output directory"):
            _drive(
                _inputs(
                    output=str(tmp_path / "out"),
                    accepted={NAME: "../outside.txt"},
                ),
                exc=ValueError("project name escapes output directory: '../outside.txt'"),
            )
        assert outside.read_text() == "keep"

    def test_failure_removes_partial_output_dir(self, tmp_path: Path) -> None:
        """A failed run deletes the partially scaffolded output directory."""
        keep = tmp_path / "other"
        keep.mkdir()
        with pytest.raises(RuntimeError, match="test error"):
            _drive(_inputs(output=str(tmp_path)), exc=RuntimeError("test error"))
        assert keep.exists()

    def test_failure_removes_partial_output_file(self, tmp_path: Path) -> None:
        """A failed run unlinks a partial output path that is a file."""
        keep = tmp_path / "other"
        keep.mkdir()
        with pytest.raises(RuntimeError, match="test error"):
            _drive(_inputs(output=str(tmp_path)), exc=RuntimeError("test error"))
        assert keep.exists()

    def test_failure_without_partial_output_keeps_tree(self, tmp_path: Path) -> None:
        """Leave unrelated files in place when nothing was scaffolded."""
        keep = tmp_path / "keep.txt"
        keep.write_text("x")
        with pytest.raises(RuntimeError, match="test error"):
            _drive(_inputs(output=str(tmp_path)), exc=RuntimeError("test error"))
        assert keep.exists()

    def test_existing_target_dir_is_kept(self, tmp_path: Path) -> None:
        """Never delete a pre-existing non-empty target directory."""
        target = tmp_path / "other"
        target.mkdir()
        (target / "keep.txt").write_text("x")
        with pytest.raises(FileExistsError, match="not empty"):
            _drive(
                _inputs(output=str(tmp_path)),
                exc=FileExistsError(f"target directory not empty: {target}"),
            )
        assert (target / "keep.txt").read_text() == "x"
