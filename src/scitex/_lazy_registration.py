#!/usr/bin/env python3
# File: src/scitex/_lazy_registration.py
"""Pre-register peer standalones lazily, without executing any of them.

``import scitex.io`` must resolve immediately (to a lazy proxy) while the
``scitex_io`` module body -- and its transitive cv2 / docx / torch imports --
runs only on first attribute access. That keeps ``import scitex`` fast and,
just as important, side-effect free: a peer that configures logging, opens a
connection or reads config at import must not do so because the umbrella was
imported.

``importlib.util.find_spec("pkg.sub")`` is NOT side-effect free: it imports
``pkg`` to read ``pkg.__path__``. :func:`find_spec_without_importing` walks
the dotted name with :class:`importlib.machinery.PathFinder` instead, so a
dotted target such as ``scitex_etc.media`` is located without running
``scitex_etc/__init__.py``.
"""

from __future__ import annotations

import importlib.util as _importlib_util
import sys
from importlib.machinery import ModuleSpec, PathFinder
from typing import Mapping, Optional


def _loaded_spec(name: str) -> Optional[ModuleSpec]:
    """``sys.modules[name].__spec__`` read past any LazyLoader proxy."""
    try:
        return object.__getattribute__(sys.modules[name], "__spec__")
    except AttributeError:
        return None


def find_spec_without_importing(name: str) -> Optional[ModuleSpec]:
    """Locate module ``name`` without executing it or any parent package.

    A module already in ``sys.modules`` answers from its own spec, read
    WITHOUT triggering a lazy proxy (``importlib.util.find_spec`` on a
    LazyLoader proxy reads ``__spec__`` through the proxy and so executes the
    deferred module body). Otherwise the top-level package is found through
    the normal finders (which never execute it) and each further component is
    searched for in the parent spec's ``submodule_search_locations``.
    """
    if name in sys.modules:
        return _loaded_spec(name)
    top, *rest = name.split(".")
    spec = _loaded_spec(top) if top in sys.modules else _importlib_util.find_spec(top)
    for part in rest:
        if spec is None or not spec.submodule_search_locations:
            return None
        spec = PathFinder.find_spec(
            f"{spec.name}.{part}", list(spec.submodule_search_locations)
        )
    return spec


def register_lazy_modules(
    reexports: Mapping[str, str], fallbacks: Mapping[str, str]
) -> None:
    """Register ``scitex.<short>`` -> lazy proxy of each peer in ``reexports``.

    For each short name the primary peer is tried, then its fallback (the
    security-ADR conflict case); the first locatable candidate wins. A peer
    already imported earlier in the process is reused as-is.
    """
    for short, primary in reexports.items():
        candidates = [primary]
        fallback = fallbacks.get(short)
        if fallback is not None:
            candidates.append(fallback)
        hit = next((c for c in candidates if c in sys.modules), None)
        if hit is not None:
            sys.modules[f"scitex.{short}"] = sys.modules[hit]
            continue
        for target in candidates:
            try:
                spec = find_spec_without_importing(target)
            except (ImportError, ValueError):
                continue  # unlocatable candidate -- try the next
            if spec is None or spec.loader is None:
                continue  # missing optional dep -- try fallback, else proxy
            spec.loader = _importlib_util.LazyLoader(spec.loader)
            module = _importlib_util.module_from_spec(spec)
            sys.modules[target] = module
            sys.modules[f"scitex.{short}"] = module
            spec.loader.exec_module(module)  # records spec; defers body
            break


# EOF
