#!/usr/bin/env python3
"""Output of ``scitex web get-urls`` and ``get-image-urls``: text, file and JSON."""

import json

import pytest

from scitex.cli.web import _report_error, _report_urls, web

PAGE = "https://example.com"
FOUND = ["https://example.com/a.pdf", "https://example.com/b.pdf"]


def test_json_output_is_one_object_with_every_url(capsys):
    # Arrange
    # Act
    _report_urls(PAGE, FOUND, "URLs", None, True)
    # Assert
    assert json.loads(capsys.readouterr().out)["data"] == {
        "url": PAGE,
        "count": 2,
        "urls": FOUND,
    }


def test_json_output_for_an_empty_page_is_still_json(capsys):
    # Arrange
    # Act
    _report_urls(PAGE, [], "URLs", None, True)
    # Assert
    assert json.loads(capsys.readouterr().out)["data"]["count"] == 0


def test_output_file_holds_one_url_per_line(tmp_path):
    # Arrange
    target = tmp_path / "new" / "urls.txt"
    # Act
    _report_urls(PAGE, FOUND, "URLs", str(target), False)
    # Assert
    assert target.read_text().splitlines() == FOUND


def test_no_file_is_written_when_nothing_was_found(tmp_path):
    # Arrange
    target = tmp_path / "urls.txt"
    # Act
    _report_urls(PAGE, [], "URLs", str(target), False)
    # Assert
    assert not target.exists()


def test_an_error_is_reported_as_json(capsys):
    # Arrange
    # Act
    _report_error(ValueError("no such page"), True)
    # Assert
    assert json.loads(capsys.readouterr().out)["success"] is False


@pytest.mark.parametrize("name", ["get-urls", "get-image-urls"])
def test_read_commands_offer_json(name):
    # Arrange
    command = web.commands[name]
    # Act
    flags = {flag for param in command.params for flag in param.opts}
    # Assert
    assert "--json" in flags


@pytest.mark.parametrize("name", ["get-urls", "get-image-urls", "download-images"])
def test_help_shows_an_example(name):
    # Arrange
    command = web.commands[name]
    # Act
    text = command.help
    # Assert
    assert f"$ scitex web {name} https://" in text
