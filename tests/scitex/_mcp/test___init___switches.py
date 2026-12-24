#!/usr/bin/env python3
"""A package switched off in the scitex-dev configuration is not loaded."""

import sys

import pytest

fastmcp = pytest.importorskip("fastmcp")

from scitex._mcp import get_tools_sync, register_all_tools  # noqa: E402


@pytest.fixture
def peer(tmp_path, monkeypatch):
    """An importable package with one tool; its name is not used elsewhere."""
    name = "switchable_peer_fixture"
    (tmp_path / name).mkdir()
    (tmp_path / name / "__init__.py").write_text("")
    (tmp_path / name / "_mcp_server.py").write_text(
        "from fastmcp import FastMCP\n"
        "mcp = FastMCP('peer')\n"
        "@mcp.tool()\n"
        "def status() -> str:\n"
        "    return 'ok'\n"
    )
    monkeypatch.syspath_prepend(str(tmp_path))
    yield name
    for module in [m for m in sys.modules if m.split(".")[0] == name]:
        del sys.modules[module]


def _register(peer, switches):
    server = fastmcp.FastMCP("umbrella")
    register_all_tools(
        server,
        iter_registry=lambda: [("switchable-peer", peer, "switchable")],
        package_switches=switches,
    )
    return set(get_tools_sync(server))


def test_enabled_package_is_mounted(peer):
    # Arrange
    switches = {"switchable-peer": True}
    # Act
    tools = _register(peer, switches)
    # Assert
    assert "switchable_status" in tools


def test_disabled_package_is_not_mounted(peer):
    # Arrange
    switches = {"switchable-peer": False}
    # Act
    tools = _register(peer, switches)
    # Assert
    assert "switchable_status" not in tools


def test_disabled_package_is_not_imported(peer):
    # Arrange
    switches = {"switchable-peer": False}
    # Act
    _register(peer, switches)
    # Assert
    assert peer not in sys.modules


# EOF
