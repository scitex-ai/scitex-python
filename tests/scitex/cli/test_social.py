#!/usr/bin/env python3
"""``scitex social`` sends commands the installed socialia understands."""

import subprocess
import sys

import click
import pytest

pytest.importorskip("socialia")

from socialia.cli._click_cli import main_group  # noqa: E402

from scitex.cli.social import social  # noqa: E402

_CASES = [
    ["delete", "twitter", "1", "--yes", "--json"],
    ["analytics", "show-realtime", "--json"],
    ["analytics", "show-pageviews", "--path", "/blog"],
    ["analytics", "show-sources", "--start", "30daysAgo", "--json"],
    ["feed", "twitter", "--json"],
]


def _sent(argv, tmp_path):
    """The command line ``scitex social ARGV`` hands to socialia.

    A stand-in ``socialia`` package earlier on the path records it.
    """
    pkg = tmp_path / "socialia"
    pkg.mkdir()
    (pkg / "__init__.py").write_text("")
    (pkg / "__main__.py").write_text("import sys; print(chr(31).join(sys.argv[1:]))")
    code = (
        "import os, sys; os.environ['PYTHONPATH'] = sys.argv[1]\n"
        "from scitex.cli.social import social; social(sys.argv[2:])"
    )
    out = subprocess.run(
        [sys.executable, "-c", code, str(tmp_path), *argv],
        capture_output=True,
        text=True,
        check=True,
    )
    return out.stdout.strip().splitlines()[-1].split(chr(31))


@pytest.mark.parametrize("argv", _CASES, ids=lambda a: " ".join(a[:2]))
def test_command_parses_in_the_installed_socialia(argv, tmp_path):
    # Arrange
    sent = _sent(argv, tmp_path)
    command, ctx = main_group, click.Context(main_group)
    # Act: walk to the leaf, then let it parse what is left (nothing is run)
    while isinstance(command, click.Group):
        _, command, sent = command.resolve_command(ctx, sent)
    parsed = command.make_context("leaf", sent)
    # Assert
    assert parsed.params["as_json"] is ("--json" in argv)


def test_delete_passes_the_confirmation_on(tmp_path):
    # Arrange
    argv = ["delete", "twitter", "1", "--yes"]
    # Act
    sent = _sent(argv, tmp_path)
    # Assert
    assert sent == ["delete-post", "twitter", "1", "--yes"]


def test_delete_without_yes_does_not_confirm(tmp_path):
    # Arrange
    argv = ["delete", "twitter", "1"]
    # Act
    sent = _sent(argv, tmp_path)
    # Assert
    assert "--yes" not in sent


def test_social_is_a_group():
    # Arrange
    names = set(social.commands)
    # Act
    present = {"post", "delete", "analytics"} <= names
    # Assert
    assert present


# EOF
