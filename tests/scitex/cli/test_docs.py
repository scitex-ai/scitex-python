#!/usr/bin/env python3
"""``scitex docs build`` reports a failed build as a failure."""

import json
import subprocess
import sys

from scitex.cli.docs import _build_errors


def _build(*flags):
    return subprocess.run(
        [sys.executable, "-m", "scitex", "docs", "build"]
        + ["--package", "no-such-package-at-all", *flags],
        capture_output=True,
        text=True,
        timeout=60,
    )


def test_errors_nested_under_a_format_are_found():
    # Arrange
    result = {"html": {"error": "Sphinx failed"}, "json": "/tmp/out"}
    # Act
    errors = _build_errors(result)
    # Assert
    assert errors == ["Sphinx failed"]


def test_a_successful_build_has_no_errors():
    # Arrange
    result = {"html": "/tmp/out"}
    # Act
    errors = _build_errors(result)
    # Assert
    assert errors == []


def test_json_reports_failure_and_exits_nonzero():
    # Arrange
    # Act
    out = _build("--json")
    # Assert
    assert (json.loads(out.stdout)["success"], out.returncode) == (False, 1)


# EOF
