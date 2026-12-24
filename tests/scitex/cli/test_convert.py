#!/usr/bin/env python3
"""``scitex bundle``: conversion never replaces a file unasked; checks are real."""

import json
import zipfile

import pytest
from click.testing import CliRunner

from scitex.cli.convert import convert


def _bundle(path, spec):
    with zipfile.ZipFile(path, "w") as zf:
        zf.writestr("spec.json", json.dumps(spec))
    return path


def _spec(**extra):
    schema = {"name": "scitex.plt.figure", "version": "1.0.0"}
    return {"schema": schema, "type": "figure", "panels": [], **extra}


def _run(*args):
    return CliRunner().invoke(convert, [str(a) for a in args])


@pytest.mark.parametrize("json_flag", [[], ["--json"]])
def test_existing_output_is_kept_without_overwrite(tmp_path, json_flag):
    # Arrange
    src = _bundle(tmp_path / "a.figz", _spec())
    out = tmp_path / "a.stx"
    out.write_text("precious")
    # Act
    result = _run("convert", src, *json_flag)
    # Assert
    assert (out.read_text(), result.exit_code != 0) == ("precious", True)


@pytest.mark.parametrize("json_flag", [[], ["--json"]])
def test_stx_input_is_not_rewritten(tmp_path, json_flag):
    # Arrange
    src = _bundle(tmp_path / "a.stx", _spec())
    before = src.read_bytes()
    # Act
    _run("convert", src, "--overwrite", *json_flag)
    # Assert
    assert src.read_bytes() == before


def test_overwrite_replaces_the_output(tmp_path):
    # Arrange
    src = _bundle(tmp_path / "a.figz", _spec(title="new"))
    out = tmp_path / "a.stx"
    out.write_text("old")
    # Act
    _run("convert", src, "--overwrite", "--json")
    # Assert
    with zipfile.ZipFile(out) as zf:
        assert json.loads(zf.read("spec.json"))["title"] == "new"


def test_info_reads_a_bundle(tmp_path):
    # Arrange
    src = _bundle(tmp_path / "a.stx", _spec())
    # Act
    result = _run("info", src)
    # Assert
    assert "Type: figure" in result.output


def test_validate_refuses_a_spec_without_schema(tmp_path):
    # Arrange
    src = _bundle(tmp_path / "a.stx", {"type": "figure"})
    # Act
    result = _run("validate", src)
    # Assert
    assert (result.exit_code, "INVALID" in result.output) == (1, True)


def test_validate_accepts_a_complete_spec(tmp_path):
    # Arrange
    src = _bundle(tmp_path / "a.stx", _spec())
    # Act
    result = _run("validate", src)
    # Assert
    assert result.exit_code == 0, result.output


# EOF
