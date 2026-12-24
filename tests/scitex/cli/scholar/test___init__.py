#!/usr/bin/env python3
"""Surface contract for ``scitex.cli.scholar``.

The scholar CLI package mounts the ``scholar`` click group and its
subcommands (``fetch``, ``library``, ``jobs``, ``gui``, …). These tests
pin the public surface and that ``scholar`` is a real click group with
mounted subcommands. No mocks — the click group is exercised directly.
"""

import json

import click
import pytest
from click.testing import CliRunner

import scitex.cli.scholar as scholar_pkg

_EXPECTED_SUBCOMMANDS = ["fetch", "library", "jobs", "gui", "bibtex", "search"]


def test_scholar_is_a_click_group():
    # Arrange
    group = scholar_pkg.scholar
    # Act
    is_group = isinstance(group, click.Group)
    # Assert
    assert is_group


def test_scholar_group_has_mounted_subcommands():
    # Arrange
    group = scholar_pkg.scholar
    # Act
    commands = group.commands
    # Assert
    assert len(commands) > 0


@pytest.mark.parametrize("name", _EXPECTED_SUBCOMMANDS)
def test_expected_subcommand_is_mounted(name):
    # Arrange
    group = scholar_pkg.scholar
    # Act
    present = name in group.commands
    # Assert
    assert present, f"scitex.cli.scholar is missing subcommand {name!r}"


def test_gui_is_the_command_scitex_scholar_ships():
    # Arrange
    from scitex_scholar._cli_main import cli as peer

    # Act
    mounted = scholar_pkg.scholar.commands["gui"]
    # Assert
    assert mounted is peer.commands["gui"]


def test_fetch_dry_run_lists_the_entries_of_a_bibtex_file(tmp_path):
    # Arrange
    bib = tmp_path / "refs.bib"
    bib.write_text(
        "@article{cook2013, title={Seizure advisory system}, year={2013}}\n"
        "@article{karoly2017, title={Circadian profile}, year={2017}}\n"
    )
    args = ["fetch", "--from-bibtex", str(bib), "--dry-run", "--json"]
    # Act
    result = CliRunner().invoke(scholar_pkg.scholar, args)
    # Assert
    assert json.loads(result.output)["data"]["papers"] == [
        {"key": "cook2013", "title": "Seizure advisory system"},
        {"key": "karoly2017", "title": "Circadian profile"},
    ]


# EOF
