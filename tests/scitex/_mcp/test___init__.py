#!/usr/bin/env python3
# Timestamp: 2026-05-31
# File: tests/scitex/test_mcp_entrypoint.py
"""Tests for the single umbrella MCP entrypoint (``scitex._mcp``).

The umbrella MCP server is a thin registry-mounting coordinator: it mounts
every non-archived peer's FastMCP under a brand-prefixed namespace and folds
in umbrella-only inline tools. These tests assert the collapse preserved
behavior:

* the unified server builds and exposes its public API,
* it mounts >0 peer servers with brand-prefix namespacing,
* each figure tool has one name (figrecipe_*), and namespace aliases
  (crossref-local -> crossref) are applied,
* umbrella-only tool families survive,
* a missing optional peer does not crash the peer-extras registration.
"""

from __future__ import annotations

import pytest

fastmcp = pytest.importorskip("fastmcp")


def _entrypoint():
    """Return the scitex._mcp module, skipping if FastMCP is unavailable."""
    from scitex import _mcp

    if not _mcp.FASTMCP_AVAILABLE or _mcp.mcp is None:
        pytest.skip("umbrella MCP server not initialized")
    return _mcp


def _mounted_prefixes(mcp_server) -> set:
    """Namespaces of mounted peers — robust across FastMCP 2.x / 3.x."""
    from scitex._mcp import mounted_namespaces

    return mounted_namespaces(mcp_server)


def test_server_name_is_scitex():
    # Arrange
    _mcp = _entrypoint()
    # Act
    name = getattr(_mcp.mcp, "name", None)
    # Assert
    assert name == "scitex"


def test_public_api_exposes_main():
    # Arrange
    _mcp = _entrypoint()
    # Act
    has_main = callable(getattr(_mcp, "main", None))
    # Assert
    assert has_main is True


def test_public_api_exposes_run_server():
    # Arrange
    _mcp = _entrypoint()
    # Act
    has_run = callable(getattr(_mcp, "run_server", None))
    # Assert
    assert has_run is True


def test_mounts_more_than_zero_peers():
    # Arrange
    _mcp = _entrypoint()
    # Act
    prefixes = _mounted_prefixes(_mcp.mcp)
    # Assert
    assert len(prefixes) > 0


# Core peers are hard dependencies of the umbrella (pyproject [project]).
@pytest.mark.parametrize("peer", ["io", "stats", "scholar"])
def test_core_peer_mounted_with_brand_prefix(peer):
    # Arrange
    _mcp = _entrypoint()
    # Act
    prefixes = _mounted_prefixes(_mcp.mcp)
    # Assert
    assert peer in prefixes


def test_figrecipe_tools_have_no_second_name():
    # Arrange
    _mcp = _entrypoint()
    # Act
    local = set(_mcp.get_tools_sync(_mcp.mcp))
    # Assert
    assert [n for n in local if n.startswith("plt_stx_")] == []


def test_the_other_name_of_figrecipe_is_skipped_without_the_registry_rule():
    # Arrange
    from scitex._mcp import _LOCAL_UNMOUNTABLE

    package = "scitex-plt"
    # Act
    skipped = package in _LOCAL_UNMOUNTABLE
    # Assert
    assert skipped is True


@pytest.mark.parametrize(
    "family",
    ["introspect", "usage", "docs", "skills", "template", "tunnel"],
)
def test_umbrella_only_family_present(family):
    # Arrange
    _mcp = _entrypoint()
    # Act
    local = set(_mcp.get_tools_sync(_mcp.mcp))
    # Assert
    assert any(n.startswith(family + "_") for n in local)


def _crossref_mounted() -> bool:
    """True when crossref-local (an optional extra) is importable + mounted."""
    _mcp = _entrypoint()
    return "crossref" in _mounted_prefixes(_mcp.mcp)


@pytest.mark.skipif(
    not _crossref_mounted(), reason="crossref-local (optional extra) not installed"
)
def test_crossref_namespace_alias_applied():
    # Arrange
    _mcp = _entrypoint()
    # Act
    prefixes = _mounted_prefixes(_mcp.mcp)
    # Assert
    assert "crossref-local" not in prefixes


def test_iter_registry_excludes_orochi_orchestrator():
    # Arrange
    from scitex._mcp import _iter_registry

    # Act
    pip_names = {row[0] for row in _iter_registry()}
    # Assert
    assert "scitex-orochi" not in pip_names


def test_iter_registry_excludes_types_zero_tool_peer():
    # Arrange
    from scitex._mcp import _iter_registry

    # Act
    pip_names = {row[0] for row in _iter_registry()}
    # Assert
    assert "scitex-types" not in pip_names


def test_iter_registry_includes_core_library_peer():
    # Arrange
    from scitex._mcp import _iter_registry

    # Act
    pip_names = {row[0] for row in _iter_registry()}
    # Assert
    assert "scitex-io" in pip_names


def test_mount_skip_true_for_types_zero_tool_peer():
    # Arrange
    from scitex._mcp import _mount_skip

    # Act
    skipped = _mount_skip("scitex-types", {"import_name": "scitex_types"})
    # Assert
    assert skipped is True


def test_mount_skip_true_for_orochi_orchestrator():
    # Arrange
    from scitex._mcp import _mount_skip

    # Act
    skipped = _mount_skip("scitex-orochi", {"import_name": "scitex_orochi"})
    # Assert
    assert skipped is True


def test_local_unmountable_fallback_lists_zero_tool_peers():
    # Arrange — the fallback set used when the installed scitex-dev predates
    # the ``is_mcp_mountable`` SSoT. Must stay in sync with scitex-dev
    # ``_core._MCP_UNMOUNTABLE`` so str/types/orochi are skipped either way.
    from scitex._mcp import _LOCAL_UNMOUNTABLE

    expected = {"scitex-orochi", "scitex-types", "scitex-str"}
    # Act
    covered = expected <= _LOCAL_UNMOUNTABLE
    # Assert
    assert covered is True


def test_mount_skip_true_for_str_via_local_fallback():
    # Arrange — force the fallback path by masking scitex-dev's helper so the
    # test is independent of the installed scitex-dev version.
    import builtins

    from scitex import _mcp

    real_import = builtins.__import__

    def _blocked(name, *args, **kwargs):
        if name == "scitex_dev._ecosystem._core":
            raise ImportError("blocked for test")
        return real_import(name, *args, **kwargs)

    builtins.__import__ = _blocked
    try:
        # Act
        skipped = _mcp._mount_skip("scitex-str", {"import_name": "scitex_str"})
    finally:
        builtins.__import__ = real_import
    # Assert
    assert skipped is True


def test_mount_skip_false_for_core_library_peer():
    # Arrange
    from scitex._mcp import _mount_skip

    # Act
    skipped = _mount_skip("scitex-io", {"import_name": "scitex_io"})
    # Assert
    assert skipped is False


def test_peer_extras_registration_folds_in_the_linter_tools():
    # Arrange
    from fastmcp import FastMCP

    from scitex._mcp import _peer_extras, get_tools_sync

    probe = FastMCP(name="probe")
    # Act
    _peer_extras.register_peer_extras(probe)
    local = set(get_tools_sync(probe))
    # Assert
    assert any(n.startswith("linter_") for n in local)

# --------------------------------------------------------------------------- #
# Import is side-effect free: the server (and its threaded peer resolve) is
# built only on first access to ``mcp``. Checked in a fresh interpreter so a
# server already built by another test in this process cannot mask it.
# --------------------------------------------------------------------------- #

_PROBE_IMPORT_ONLY = """
import json, sys, threading
import scitex._mcp as m
import scitex.mcp_server  # back-compat shim must not build it either
print(json.dumps({
    "built": m._server is not None,
    "resolver_threads": [t.name for t in threading.enumerate()
                         if t.name.startswith("scitex-mcp-resolve-")],
}))
"""

_PROBE_ACCESS = """
import json
import scitex._mcp as m
from scitex.mcp_server import mcp as via_shim
first = m.mcp
print(json.dumps({
    "same_object": first is m.mcp is via_shim is m.get_server(),
    "name": first.name,
}))
"""


def _run_probe(code: str) -> dict:
    import json
    import os
    import subprocess
    import sys

    env = {**os.environ, "SCITEX_MCP_PEER_TIMEOUT": "60"}
    proc = subprocess.run(
        [sys.executable, "-c", code],
        capture_output=True,
        text=True,
        timeout=300,
        env=env,
        check=True,
    )
    return json.loads(proc.stdout.strip().splitlines()[-1])


def test_importing_mcp_module_does_not_build_server():
    # Arrange
    probe = _PROBE_IMPORT_ONLY
    # Act
    result = _run_probe(probe)
    # Assert
    assert result == {"built": False, "resolver_threads": []}


def test_mcp_attribute_builds_one_shared_server_on_first_access():
    # Arrange
    probe = _PROBE_ACCESS
    # Act
    result = _run_probe(probe)
    # Assert
    assert result == {"same_object": True, "name": "scitex"}


def test_unknown_module_attribute_raises_attribute_error():
    # Arrange
    from scitex import _mcp

    # Act
    has_attr = hasattr(_mcp, "no_such_attribute")
    # Assert
    assert has_attr is False


# EOF
