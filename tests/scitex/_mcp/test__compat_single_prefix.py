#!/usr/bin/env python3
"""Mounted tools carry their package's name once."""

import asyncio

import pytest

fastmcp = pytest.importorskip("fastmcp")

from scitex._mcp._compat import (  # noqa: E402
    get_tools_sync,
    safe_mount,
    single_prefix_names,
)


def _server(*names):
    server = fastmcp.FastMCP("peer")
    for name in names:

        def tool() -> str:
            return "called"

        server.tool(name=name)(tool)
    return server


def _mounted(namespace, *names, retired=()):
    parent, peer = fastmcp.FastMCP("umbrella"), _server(*names)
    renames = single_prefix_names(peer, namespace, retired)
    safe_mount(parent, peer, namespace=namespace, tool_names=renames)
    return parent


@pytest.mark.parametrize(
    "namespace,name,retired,expected",
    [
        ("clew", "clew_status", (), "clew_status"),
        ("clew", "status", (), "clew_status"),
        ("clew", "clewness_get", (), "clew_clewness_get"),
        ("agent_container", "agent_container_start", (), "agent_container_start"),
        ("hub", "cloud_sdk_data_get", ("cloud",), "hub_sdk_data_get"),
    ],
)
def test_public_name(namespace, name, retired, expected):
    # Arrange
    parent = _mounted(namespace, name, retired=retired)
    # Act
    public = set(get_tools_sync(parent))
    # Assert
    assert public == {expected}


def test_a_tool_keeps_its_name_when_the_short_one_is_taken():
    # Arrange
    parent = _mounted("clew", "clew_status", "status")
    # Act
    public = set(get_tools_sync(parent))
    # Assert
    assert public == {"clew_status", "clew_clew_status"}


def test_a_renamed_tool_can_be_called():
    # Arrange
    parent = _mounted("clew", "clew_status")
    # Act
    result = asyncio.run(_call(parent, "clew_status"))
    # Assert
    assert "called" in str(result)


async def _call(server, name):
    async with fastmcp.Client(server) as client:
        return await client.call_tool(name, {})


# EOF
