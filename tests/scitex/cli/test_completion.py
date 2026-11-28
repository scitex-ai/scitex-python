#!/usr/bin/env python3
# File: ./tests/scitex/cli/test_completion.py

"""Tests for the canonical ``completion`` noun group (doctrine §1b).

Contract (CLI-standardization slice 5, operator-confirmed 2026-07-07):
- ``completion`` is a GROUP (bare invocation shows help; never installs),
- verbs: ``install [--shell] [--dry-run]`` and ``status``,
- ``install`` writes a drop-in and never edits an rc file; ``--dry-run``
  prints the target path and writes nothing,
- the old ``bash``/``zsh``/``fish`` script-dump leaves are hidden
  warn-phase deprecated aliases.

No mocks: runs the real click app via CliRunner; PATH-dependent cases
skip when the ``scitex`` binary is unavailable.
"""

import re

import pytest
from click.testing import CliRunner

from scitex.cli.completion import completion



def _all_output(result) -> str:
    """stdout + stderr regardless of the CliRunner mix_stderr era."""
    out = result.output
    try:
        out += result.stderr
    except (ValueError, AttributeError):
        pass
    return out


@pytest.fixture(scope="module")
def group_help_result():
    return CliRunner().invoke(completion, ["--help"])


class TestCompletionGroupHelp:
    """The group lists its verbs and hides the deprecated leaves."""

    def test_group_help_exits_zero(self, group_help_result):
        # Arrange
        result = group_help_result
        # Act
        exit_code = result.exit_code
        # Assert
        assert exit_code == 0

    @pytest.mark.parametrize("verb", ["install", "status"])
    def test_group_help_lists_canonical_verb(self, group_help_result, verb):
        # Arrange
        output = group_help_result.output
        # Act
        listed = re.search(rf"^  {verb}\s", output, re.M)
        # Assert
        assert listed is not None

    @pytest.mark.parametrize("leaf", ["bash", "zsh", "fish"])
    def test_group_help_hides_deprecated_script_leaf(self, group_help_result, leaf):
        # Arrange
        output = group_help_result.output
        # Act
        listed = re.search(rf"^  {leaf}\s", output, re.M)
        # Assert
        assert listed is None

    def test_bare_group_invocation_shows_help_not_install(self, tmp_path):
        # Arrange
        runner = CliRunner()
        # Act
        result = runner.invoke(completion, [], env={"HOME": str(tmp_path)})
        # Assert
        assert ("install" in result.output, list(tmp_path.iterdir())) == (True, [])


def _env(home):
    return {
        "HOME": str(home),
        "XDG_DATA_HOME": None,
        "XDG_CONFIG_HOME": None,
        "BASH_COMPLETION_USER_DIR": None,
    }


def _dropin(home):
    return home / ".local" / "share" / "bash-completion" / "completions" / "scitex"


_RC_TEXT = "# user rc\n"


class TestCompletionInstallDryRun:
    """--dry-run prints the target drop-in and never touches the filesystem."""

    def test_dry_run_prints_target_and_writes_nothing(self, tmp_path):
        # Arrange
        runner = CliRunner()
        # Act
        result = runner.invoke(
            completion, ["install", "--dry-run", "--shell", "bash"], env=_env(tmp_path)
        )
        # Assert
        assert (
            result.exit_code,
            str(_dropin(tmp_path)) in result.output,
            list(tmp_path.iterdir()),
        ) == (0, True, [])


class TestCompletionInstall:
    """install writes a drop-in and never edits a shell rc file (scitex-dev#1127)."""

    def test_install_writes_dropin_and_leaves_rc_untouched(self, tmp_path):
        # Arrange
        (tmp_path / ".bashrc").write_text(_RC_TEXT)
        runner = CliRunner()
        # Act
        result = runner.invoke(
            completion, ["install", "--shell", "bash"], env=_env(tmp_path)
        )
        # Assert
        assert (
            result.exit_code,
            "_SCITEX_COMPLETE=bash_complete" in _dropin(tmp_path).read_text(),
            (tmp_path / ".bashrc").read_text(),
        ) == (0, True, _RC_TEXT)

    def test_legacy_rc_block_is_reported_not_edited(self, tmp_path):
        # Arrange: the block the old installer appended.
        legacy = (
            "# scitex tab completion\n"
            'eval "$(_SCITEX_COMPLETE=bash_source /usr/bin/scitex)"\n'
        )
        (tmp_path / ".bashrc").write_text(_RC_TEXT + legacy)
        runner = CliRunner()
        # Act
        runner.invoke(completion, ["install", "--shell", "bash"], env=_env(tmp_path))
        # Assert
        assert (tmp_path / ".bashrc").read_text() == _RC_TEXT + legacy

    def test_status_reports_the_dropin(self, tmp_path):
        # Arrange
        runner = CliRunner()
        runner.invoke(completion, ["install", "--shell", "bash"], env=_env(tmp_path))
        # Act
        result = runner.invoke(
            completion, ["status", "--json"], env={**_env(tmp_path), "SHELL": "/bin/bash"}
        )
        # Assert
        assert ('"installed": true' in result.output, str(_dropin(tmp_path)) in result.output) == (
            True,
            True,
        )


class TestCompletionStatus:
    """`completion status` reports without side effects."""

    def test_status_exits_zero(self):
        # Arrange
        runner = CliRunner()
        # Act
        result = runner.invoke(completion, ["status"])
        # Assert
        assert result.exit_code == 0

    def test_status_prints_the_report_header(self):
        # Arrange
        runner = CliRunner()
        # Act
        result = runner.invoke(completion, ["status"])
        # Assert
        assert "Shell Completion Status" in result.output


class TestDeprecatedScriptLeaves:
    """Old bash/zsh/fish leaves still work but warn (warn-phase)."""

    def test_bash_leaf_still_prints_the_script(self):
        # Arrange
        runner = CliRunner()
        # Act
        result = runner.invoke(completion, ["bash"])
        # Assert
        assert "_SCITEX_COMPLETE=bash_complete" in result.output

    def test_bash_leaf_warns_about_deprecation(self):
        # Arrange
        runner = CliRunner()
        # Act
        result = runner.invoke(completion, ["bash"])
        # Assert
        assert "deprecated" in _all_output(result)

    def test_bash_leaf_exits_zero(self):
        # Arrange
        runner = CliRunner()
        # Act
        result = runner.invoke(completion, ["bash"])
        # Assert
        assert result.exit_code == 0


# EOF
