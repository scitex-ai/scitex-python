#!/usr/bin/env python3
"""``scitex docs build`` reports a failed build as a failure."""

import json
import subprocess
import sys

from scitex.cli.docs import _build_errors, _readable_docs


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


def _read(package):
    """One package needs an extra, one is not installed."""
    if package == "needs-extra":
        raise ImportError("needs-extra requires Django")
    if package == "unknown":
        raise LookupError("unknown")
    return {"pages": [package]}


def test_a_package_that_cannot_be_read_does_not_hide_the_others():
    # Arrange
    packages = ["first", "needs-extra", "unknown", "last"]
    # Act
    docs, _ = _readable_docs(packages, _read)
    # Assert
    assert docs == {"first": {"pages": ["first"]}, "last": {"pages": ["last"]}}


def test_skipped_packages_are_named_with_the_reason():
    # Arrange
    packages = ["first", "needs-extra", "unknown"]
    # Act
    _, skipped = _readable_docs(packages, _read)
    # Assert
    assert skipped == {"needs-extra": "needs-extra requires Django"}


# EOF
