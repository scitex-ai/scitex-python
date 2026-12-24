"""`scitex api list`: the global listing over installed packages (scitex-sdk aggregate).

These tests pin this command's own contract, not the content of scitex-sdk's
declared API. That content changes with each scitex-sdk release (the
operation prefix moved from /api/v1/scitex-sdk to /api/v1/sdk, and a former
rule violation was fixed), and that must not fail scitex's suite.
"""

import json

import pytest
from click.testing import CliRunner

pytest.importorskip("scitex_sdk.app.api_inventory")

from scitex.cli.api import api  # noqa: E402


@pytest.fixture(scope="module")
def sdk_listing():
    result = CliRunner().invoke(
        api, ["list", "--package", "scitex-sdk", "--format", "json"]
    )
    assert result.exit_code == 0, result.output
    return json.loads(result.output)


def test_the_listing_names_the_packages_it_composed(sdk_listing):
    # Arrange
    doc = sdk_listing
    # Act
    packages = doc["sources"]["packages"]
    # Assert
    assert packages == ["scitex-sdk"]


def test_the_listing_carries_declared_operations_under_the_v1_api(sdk_listing):
    # Arrange
    entries = sdk_listing["entries"]
    # Act
    paths = [e["path"] for e in entries if e["kind"] == "operation"]
    # Assert
    assert paths and all(path.startswith("/api/v1/") for path in paths)


def test_json_flag_equals_format_json(sdk_listing):
    # Arrange
    runner = CliRunner()
    # Act
    result = runner.invoke(api, ["list", "--package", "scitex-sdk", "--json"])
    # Assert
    assert json.loads(result.output)["totals"] == sdk_listing["totals"]


def test_strict_exit_code_follows_the_rule_findings(sdk_listing):
    # Arrange
    totals = sdk_listing["totals"]
    violating = totals["programmatic"] != totals["conformant"]
    # Act
    result = CliRunner().invoke(api, ["list", "--package", "scitex-sdk", "--strict"])
    # Assert
    assert result.exit_code == (1 if violating else 0)
