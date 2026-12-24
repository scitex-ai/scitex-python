#!/usr/bin/env python3
# Timestamp: 2026-05-31
# File: src/scitex/_mcp/_peer_extras.py
"""Peer MCP surfaces that need umbrella-side adjustment beyond a plain mount.

The registry loop in ``__init__`` namespace-mounts each peer's FastMCP
server verbatim. A few peers need brand-naming or tool-name adjustments
that the generic loop cannot express:

* figrecipe ``fr_*`` tools -> re-exposed as ``plt_stx_*`` (scitex branding).
* socialia tools -> registered through socialia's own ``register_all_tools``
  (``social_*`` incl. ``social_analytics_*``), in addition to the full
  ``socialia_*`` mount. Delegating keeps new socialia tool modules reachable.
* scitex_dev.linter MCP tools -> ``linter_*`` (engine moved out of the
  archived scitex-linter package).

Each helper is best-effort: a missing optional peer logs and is skipped.
"""

from __future__ import annotations

import scitex_logging as slogging

logger = slogging.getLogger(__name__)

__all__ = ["register_peer_extras"]


def register_peer_extras(mcp, package_switches=None) -> None:
    """Apply the peer adjustments of every package that is not switched off."""
    switches = package_switches or {}
    if switches.get("figrecipe", True):
        _register_figrecipe_plt_stx(mcp)
    if switches.get("socialia", True):
        _register_social_core(mcp)
    if switches.get("scitex-dev", True):
        _register_linter(mcp)


def _register_figrecipe_plt_stx(mcp) -> None:
    """Re-expose figrecipe ``fr_*`` tools as ``plt_stx_*`` for scitex branding."""
    try:
        from figrecipe._mcp import server as fr_mcp
    except ImportError:
        logger.debug("figrecipe not installed — plt_stx_* tools skipped")
        return

    from ._compat import get_tools_sync

    tools = get_tools_sync(fr_mcp.mcp, include_mounted=False)
    for name, tool in tools.items():
        if name.startswith("fr_"):
            new_name = "plt_stx_" + name[len("fr_") :]
            mcp.add_tool(tool.model_copy(update={"name": new_name}))


def _register_social_core(mcp) -> None:
    """Register socialia's social_* tools via socialia's own register_all_tools."""
    try:
        from socialia._mcp.tools import register_all_tools
    except ImportError:
        logger.debug("socialia not installed — social_* tools skipped")
        return
    try:
        register_all_tools(mcp)
    except Exception as exc:  # noqa: BLE001 — diagnostic, never fatal
        logger.warning("socialia social_* registration failed: %s", exc)


def _register_linter(mcp) -> None:
    """Register scitex_dev.linter MCP tools (linter_* family)."""
    try:
        from scitex_dev.linter._mcp.tools import register_all_tools
    except ImportError:
        logger.debug("scitex-dev linter not installed — linter_* tools skipped")
        return
    try:
        register_all_tools(mcp)
    except Exception as exc:  # noqa: BLE001 — diagnostic, never fatal
        logger.warning("linter_* registration failed: %s", exc)


# EOF
