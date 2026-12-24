#!/usr/bin/env python3
# Timestamp: 2026-05-31
# File: src/scitex/_mcp/_peer_extras.py
"""Peer MCP surfaces that need umbrella-side adjustment beyond a plain mount.

The registry loop in ``__init__`` namespace-mounts each peer's FastMCP
server verbatim. A few peers need brand-naming or tool-name adjustments
that the generic loop cannot express:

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
    if switches.get("socialia", True):
        _register_social_core(mcp)
    if switches.get("scitex-dev", True):
        _register_linter(mcp)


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
