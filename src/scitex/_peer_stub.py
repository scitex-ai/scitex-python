#!/usr/bin/env python3
# File: src/scitex/_peer_stub.py
"""Stand-in module for an optional peer standalone that is not installed."""

from __future__ import annotations

from types import ModuleType


def make_missing_peer_stub(short: str, peer: str) -> ModuleType:
    """Return a `ModuleType` that raises `ImportError` on any attribute access.

    Mirrors the contract of `scitex.plt` when `figrecipe` isn't installed.
    """
    mod = ModuleType(f"scitex.{short}")
    mod.__file__ = "<scitex.re_export stub>"
    mod.__path__ = []  # mark as a package for `import scitex.<short>.<sub>`
    mod._scitex_peer_missing = True  # type: ignore[attr-defined]
    mod._scitex_peer_name = peer  # type: ignore[attr-defined]

    install_hint = (
        f"`{peer}` is required for scitex.{short}. "
        f"Install with: pip install 'scitex[{short}]' "
        f"(or: pip install {peer.replace('_', '-')})"
    )

    def __getattr__(name: str):
        if name.startswith("_"):
            raise AttributeError(name)
        raise ImportError(f"scitex.{short}.{name}: {install_hint}")

    def __dir__():
        return []

    mod.__getattr__ = __getattr__  # type: ignore[attr-defined]
    mod.__dir__ = __dir__  # type: ignore[attr-defined]
    return mod


# EOF
