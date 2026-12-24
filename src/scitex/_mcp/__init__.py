#!/usr/bin/env python3
# Timestamp: 2026-05-31
# File: src/scitex/_mcp/__init__.py
"""Single registry-mounting entrypoint for the SciTeX umbrella MCP server.

This module is the umbrella's entire MCP surface. It is a *thin coordinator*:

1. Build one unified FastMCP server.
2. Registry-mount EVERY non-archived, non-umbrella peer's FastMCP instance
   (single source of truth: ``scitex_dev._ecosystem._core.ECOSYSTEM``),
   under a brand-prefixed namespace, with the historical tool-name renames.
   New tools added to a peer's ``_mcp_server`` propagate automatically — no
   umbrella-side maintenance.
3. Skip optional peers that aren't installed (graceful).
4. Fold in the umbrella-only inline tools (``scitex._mcp._umbrella_tools``)
   and the peer surfaces that need brand/name adjustment
   (``scitex._mcp._peer_extras``), plus the umbrella documentation resources.

There is no per-peer "register_<pkg>_tools" bridge layer anymore — that was
an anti-pattern. The registry loop replaces it.

Usage:
    scitex serve                          # stdio (Claude Desktop)
    scitex serve -t sse --port 8085       # SSE (remote via SSH)
    scitex serve -t http --port 8085      # HTTP (streamable)
"""

from __future__ import annotations

import importlib
import os
import threading
import warnings
from typing import Iterable

# Load environment variables from SCITEX_ENV_SRC early.
from scitex.helpers import load_scitex_env

load_scitex_env()

# Imported after load_scitex_env(): importing scitex_logging configures the
# root logger when nothing else has, and the env loader's INFO records were
# never shown before. Building the server already imported it via the peers.
import scitex_logging as slogging
from scitex_dev import try_import_optional

from ._compat import (
    get_tools_sync,
    mounted_namespaces,
    safe_mount,
    single_prefix_names,
)

logger = slogging.getLogger(__name__)

FastMCP = try_import_optional("fastmcp", "FastMCP", pkg="scitex")
FASTMCP_AVAILABLE = FastMCP is not None

# Suppress httplib2 deprecation warnings from system pyparsing (old API).
# Must be AFTER fastmcp import (fastmcp.__init__ resets the filter) and
# BEFORE register_all_tools (which imports socialia -> google.auth -> httplib2).
warnings.filterwarnings(
    "ignore", category=DeprecationWarning, message=".*deprecated.*use.*"
)

__all__ = [
    "mcp",
    "get_server",
    "run_server",
    "main",
    "register_all_tools",
    "safe_mount",
    "get_tools_sync",
    "mounted_namespaces",
    "FASTMCP_AVAILABLE",
]

# Canonical places a FastMCP instance might live inside a peer package.
_MCP_PATH_CANDIDATES = (
    "_mcp_server",
    "mcp_server",
    "_mcp.server",
    "mcp.server",
    "_server",
    "_mcp._server",
)
_MCP_ATTR_CANDIDATES = ("mcp", "server", "app")

# Categories the umbrella does NOT mount.
_SKIP_CATEGORIES = frozenset({"umbrella", "template"})

# Packages the umbrella never mounts even when scitex-dev is too old to
# carry the ``is_mcp_mountable`` SSoT. Kept in sync with scitex-dev
# ``_core._MCP_UNMOUNTABLE``.
#   - ``scitex-orochi``: the single-instance agent-communication
#     ORCHESTRATOR — its ``mcp_server`` guards refuse to run alongside the
#     Telegram bot and it is not a per-agent tool provider, so mounting it
#     is both wrong and a cold-start hazard.
#   - ``scitex-types``: ships NO ``_mcp_server`` (zero tools) yet importing
#     it pulls the heavy scientific stack (numpy/torch/…). Probing it for a
#     non-existent FastMCP is pure cold-start waste.
#   - ``scitex-str``: likewise ships NO ``_mcp`` server (zero tools — pure
#     text-utility library) yet importing ``scitex_str`` eagerly pulls
#     pandas + numpy via its ``_search`` / ``_plot`` submodules. Same
#     cold-start waste as ``scitex-types`` (sac real-SIF re-verify of
#     umbrella 2.30.8).
#   - ``scitex-plt``: another name of figrecipe (a ``sys.modules`` alias), so
#     mounting it listed every figure tool twice.
_LOCAL_UNMOUNTABLE = frozenset(
    {"scitex-orochi", "scitex-types", "scitex-str", "scitex-plt"}
)

# Namespace overrides — registry's ``umbrella_subcommand`` may differ from
# the prefix consumers already know. Apply these renames so existing tool
# names (``crossref_search``, not ``crossref-local_search``) survive.
_NAMESPACE_ALIASES: dict[str, str] = {
    "crossref-local": "crossref",
    "openalex-local": "openalex",
    "agent-container": "agent_container",
}

# Former names of a package that its tools may still carry.
_RETIRED_PREFIXES: dict[str, tuple[str, ...]] = {
    "hub": ("cloud",),
    "crossref": ("crossref_local",),
    "openalex": ("openalex_local",),
}

# Per-peer resolve budget. Importing ONE peer's ``_mcp_server`` can hang at
# init (real case: scitex-todo's store-wedge stalls 20s+ at mcp-start). Since
# the umbrella fronts ~33 packages, a naive sequential resolve lets one hung
# peer darken EVERY peer's tools. We bound each peer's resolve and skip any
# that overruns. Override via ``SCITEX_MCP_PEER_TIMEOUT`` (seconds).
_DEFAULT_PEER_TIMEOUT = 8.0

# Budget for the second look at a peer that overran the first one. Its import
# kept running meanwhile: a peer that was only slow answers at once, a hung one
# costs this much more.
_SECOND_LOOK_TIMEOUT = 1.0


def _peer_timeout() -> float:
    """Per-peer resolve budget in seconds (``SCITEX_MCP_PEER_TIMEOUT`` env)."""
    raw = os.environ.get("SCITEX_MCP_PEER_TIMEOUT")
    if raw is None:
        return _DEFAULT_PEER_TIMEOUT
    try:
        val = float(raw)
    except (TypeError, ValueError):
        logger.warning(
            "invalid SCITEX_MCP_PEER_TIMEOUT=%r — using default %.1fs",
            raw,
            _DEFAULT_PEER_TIMEOUT,
        )
        return _DEFAULT_PEER_TIMEOUT
    return val if val > 0 else _DEFAULT_PEER_TIMEOUT


def _env_gate_key(namespace: str) -> str:
    """Return the SCITEX_MCP_USE_<NS> env-var name for a namespace."""
    return "SCITEX_MCP_USE_" + namespace.upper().replace("-", "_")


def _is_enabled(namespace: str) -> bool:
    """Honour ``SCITEX_MCP_USE_<NS>=0`` to skip a peer mount."""
    return os.environ.get(_env_gate_key(namespace), "1") != "0"


def _package_switches() -> dict[str, bool]:
    """``{package: mcp_enabled}`` from the scitex-dev configuration.

    An unreadable configuration is reported and switches nothing off.
    """
    try:
        from scitex_dev import load_config

        return {p.name: bool(p.mcp_enabled) for p in load_config().packages}
    except Exception as exc:  # noqa: BLE001 — diagnostic, never fatal
        logger.warning("scitex-dev package switches unreadable, ignored: %s", exc)
        return {}


def _resolve_peer_mcp(import_name: str):
    """Try every canonical location for a peer's FastMCP instance."""
    try:
        from fastmcp import FastMCP as _FastMCP
    except ImportError:
        return None

    for sub in _MCP_PATH_CANDIDATES:
        try:
            mod = importlib.import_module(f"{import_name}.{sub}")
        except BaseException:
            # BaseException: some peers ``sys.exit(1)`` at import if their
            # preconditions fail; SystemExit must not kill the umbrella.
            continue
        for attr in _MCP_ATTR_CANDIDATES:
            obj = getattr(mod, attr, None)
            if isinstance(obj, _FastMCP):
                return obj
    return None


def _mount_skip(pip_name: str, info: dict) -> bool:
    """Return True iff ``pip_name`` must NOT be auto-mounted.

    Prefers scitex-dev's ``is_mcp_mountable`` SSoT (which also skips the
    orchestrator ``scitex-orochi`` and any entry with ``mcp_mountable:
    False``). Falls back to the local archived/category/field checks when
    an older scitex-dev without that helper is installed, so the umbrella
    keeps working across the coordinated two-repo rollout.
    """
    try:
        from scitex_dev._ecosystem._core import is_mcp_mountable
    except ImportError:
        is_mcp_mountable = None

    if is_mcp_mountable is not None:
        return not is_mcp_mountable(pip_name)

    # Fallback (older scitex-dev): replicate the SSoT's checks inline plus
    # the local unmountable guard so the orchestrator is skipped even when
    # the installed scitex-dev predates the ``is_mcp_mountable`` helper.
    return bool(
        pip_name in _LOCAL_UNMOUNTABLE
        or info.get("archived")
        or info.get("category") in _SKIP_CATEGORIES
        or info.get("mcp_mountable") is False
    )


def _iter_registry() -> Iterable[tuple[str, str, str]]:
    """Yield ``(pip_name, import_name, namespace)`` for every mountable peer."""
    try:
        from scitex_dev._ecosystem._core import ECOSYSTEM
    except ImportError:
        logger.warning("scitex-dev not installed — peer MCP auto-mount disabled.")
        return
    from scitex.cli._lazy_subcommands import SUCCESSORS, _peer_installed

    for pip_name, info in ECOSYSTEM.items():
        if _mount_skip(pip_name, info):
            continue
        import_name = info.get("import_name")
        if not import_name:
            continue
        if import_name in SUCCESSORS and not _peer_installed(import_name):
            import_name = SUCCESSORS[import_name]
        namespace = info.get("umbrella_subcommand", pip_name.removeprefix("scitex-"))
        namespace = _NAMESPACE_ALIASES.get(namespace, namespace)
        yield pip_name, import_name, namespace


def _resolve_one_peer_bounded(
    import_name: str, namespace: str, timeout: float
) -> tuple[object, str | None]:
    """Resolve ONE peer's FastMCP in a bounded daemon thread.

    Runs ``_resolve_peer_mcp(import_name)`` in a single **daemon** thread and
    joins it for at most ``timeout`` seconds. Returns ``(peer_mcp, skip_reason)``
    where exactly one side is meaningful:

      * ``(<FastMCP>, None)`` — resolved to a mountable instance;
      * ``(None, None)``      — resolved cleanly to *no* FastMCP (optional peer
        not installed / no server object) — a silent skip, as before;
      * ``(None, "<reason>")`` — timed out (hung import) or raised at import.

    The daemon thread is *abandoned* on timeout: a wedged import (blocked on a
    lock/IO indefinitely — scitex-todo's store-wedge shape) keeps the thread
    alive, but ``daemon=True`` means it can never block interpreter exit, and
    the main thread returns after ``timeout`` regardless.
    """
    box: dict[str, object] = {}

    def _worker() -> None:
        try:
            box["result"] = _resolve_peer_mcp(import_name)
        except BaseException as exc:  # noqa: BLE001 — surfaced via box
            # BaseException: a peer may ``sys.exit()`` at import; record it as a
            # skip, never let it propagate out of the daemon thread.
            box["error"] = exc

    t = threading.Thread(
        target=_worker, name=f"scitex-mcp-resolve-{namespace}", daemon=True
    )
    t.start()
    t.join(timeout)

    if t.is_alive():
        return None, f"resolve timed out after {timeout:.1f}s (hung import)"
    if "error" in box:
        return None, f"resolve raised {box['error']!r}"
    return box.get("result"), None


def _resolve_peers_bounded(
    peers: list[tuple[str, str]], timeout: float
) -> tuple[list[tuple[str, object]], list[tuple[str, str]]]:
    """Resolve every peer's FastMCP, each bounded by ``timeout``, SERIALLY.

    Peers are resolved one at a time. Each ``(import_name, namespace)`` is
    imported in its own bounded **daemon** thread (see
    :func:`_resolve_one_peer_bounded`); a peer whose ``_mcp_server`` import
    HANGS is skipped after ``timeout`` so it can neither darken the aggregator
    nor block interpreter exit.

    Serialisation is deliberate and load-bearing: firing ~33 peer imports
    *concurrently* races the CPython import machinery and can deadlock via
    cross-thread circular imports that never occur when modules are imported
    one at a time — a hang that would strike at aggregator-import time (before
    any test runs, where pytest-timeout's per-test signal cannot fire). Only
    one import is ever in flight here, so imports stay as safe as the prior
    sequential loop while gaining the per-peer hang bound. The wall-time cost
    is the *sum* of the healthy peers' (fast) import times plus ``timeout`` per
    wedged peer — a one-time startup cost, paid for reliability.

    A peer that overran its budget gets one short second look after all others
    (``_SECOND_LOOK_TIMEOUT``), so a peer that is slow on a busy machine is not
    lost for the whole session.

    Returns ``(resolved, skipped)`` where:
      * ``resolved`` is ``[(namespace, peer_mcp), ...]`` in registry order for
        peers that produced a FastMCP instance, and
      * ``skipped`` is ``[(namespace, reason), ...]`` for peers that timed out
        (hung import) or raised during resolve.

    Peers that resolve cleanly to ``None`` (no FastMCP found — an optional peer
    that isn't installed) are silently omitted from both, matching the prior
    behavior of the sequential loop.
    """
    resolved: list[tuple[str, object]] = []
    skipped: list[tuple[str, str]] = []
    overran: list[tuple[str, str, str]] = []
    for import_name, namespace in peers:
        peer_mcp, reason = _resolve_one_peer_bounded(import_name, namespace, timeout)
        if reason is not None and "timed out" in reason:
            overran.append((import_name, namespace, reason))
        elif reason is not None:
            skipped.append((namespace, reason))
        elif peer_mcp is not None:
            resolved.append((namespace, peer_mcp))

    for import_name, namespace, first_reason in overran:
        peer_mcp, reason = _resolve_one_peer_bounded(
            import_name, namespace, min(timeout, _SECOND_LOOK_TIMEOUT)
        )
        if peer_mcp is not None:
            resolved.append((namespace, peer_mcp))
        elif reason is not None:
            skipped.append((namespace, first_reason))
    return resolved, skipped


def register_all_tools(
    mcp, *, iter_registry=None, peer_timeout=None, package_switches=None
) -> None:
    """Mount every peer's FastMCP onto the umbrella, then fold in extras.

    Order:
      1. Registry-driven ``safe_mount`` of each peer's FastMCP instance. Each
         peer's *resolve* (its ``_mcp_server`` import) runs SERIALLY, each in a
         bounded daemon thread (``SCITEX_MCP_PEER_TIMEOUT``, default 8s); a hung
         peer is SKIPPED with a warning so it can't darken the aggregator, and
         imports are never run concurrently (which would risk an import-lock
         deadlock across the full peer set).
      2. Peer surfaces needing brand/name adjustment (socialia social_*, linter).
      3. Umbrella-only inline tools (no peer owns them).

    Each peer is gated by ``SCITEX_MCP_USE_<NAMESPACE>=0`` and by its
    ``mcp_enabled`` switch in the scitex-dev configuration (both default to
    enabled). A package that is switched off is not imported.

    Args:
        mcp: the umbrella FastMCP server to mount onto.
        iter_registry: injectable ``() -> Iterable[(pip, import_name, ns)]``
            source of peers; defaults to :func:`_iter_registry` (the ecosystem
            registry). Exposed for tests so they can drive the real code path
            with hand-rolled fixture peers instead of patching module globals.
        peer_timeout: injectable per-peer resolve budget in seconds; defaults
            to :func:`_peer_timeout` (the ``SCITEX_MCP_PEER_TIMEOUT`` env var).
        package_switches: injectable ``{package: enabled}``; defaults to
            :func:`_package_switches`.
    """
    if package_switches is None:
        package_switches = _package_switches()
    iter_registry = iter_registry if iter_registry is not None else _iter_registry
    timeout = peer_timeout if peer_timeout is not None else _peer_timeout()
    mounted: set[str] = set()

    peers = [
        (import_name, namespace)
        for pip_name, import_name, namespace in iter_registry()
        if _is_enabled(namespace) and package_switches.get(pip_name, True)
    ]

    resolved, skipped = _resolve_peers_bounded(peers, timeout)

    for namespace, reason in skipped:
        logger.warning(
            "MCP peer %r %s — its tools will be unavailable this session",
            namespace,
            reason,
        )

    # Mount on the MAIN thread. The slow, hang-prone part is the peer IMPORT
    # (bounded above); the mount itself is fast and mutates shared parent-server
    # state, so it stays single-threaded here to avoid concurrent-mutation races.
    for namespace, peer_mcp in resolved:
        try:
            safe_mount(
                mcp,
                peer_mcp,
                namespace=namespace,
                tool_names=single_prefix_names(
                    peer_mcp, namespace, _RETIRED_PREFIXES.get(namespace, ())
                ),
            )
            mounted.add(namespace)
        except Exception as exc:  # noqa: BLE001 — diagnostic, never fatal
            logger.warning("MCP mount failed for %r: %s", namespace, exc)

    from ._peer_extras import register_peer_extras
    from ._umbrella_tools import register_umbrella_tools

    register_peer_extras(mcp, package_switches)
    register_umbrella_tools(mcp)

    if mounted:
        logger.info(
            "MCP umbrella mounted %d peer servers: %s",
            len(mounted),
            ", ".join(sorted(mounted)),
        )


_INSTRUCTIONS = """\
SciTeX: Python Framework for Scientific Research Automation (https://scitex.ai)

IMPORTANT: When writing Python for data analysis, visualization, or research,
ALWAYS use `import scitex as stx` and leverage these core patterns:

### @stx.session - Reproducible Experiment Tracking
```python
import scitex as stx

@stx.session
def main(param1="default", CONFIG=stx.INJECTED, plt=stx.INJECTED,
         logger=stx.INJECTED):
    \"\"\"Docstring becomes --help description.\"\"\"
    stx.io.save(results, "results.csv")
    return 0
```

### stx.io - Universal File I/O (30+ formats)
```python
stx.io.save(df, "data.csv"); stx.io.save(fig, "plot.png")  # +auto CSV
data = stx.io.load("data.csv")
```

### stx.plt - Publication-Ready Figures (Auto CSV Export)
```python
fig, ax = stx.plt.subplots()
ax.plot_line(x, y); ax.set_xyt("X", "Y", "Title")
stx.io.save(fig, "plot.png")  # plot.png + plot.csv
```

### stx.stats - Publication Statistics (23 tests)
```python
result = stx.stats.test_ttest_ind(g1, g2, return_as="dataframe")
```

## MCP Resources (Read for detailed docs):
- scitex://cheatsheet, scitex://session-tree, scitex://io-formats
- scitex://module/{io,plt,stats,scholar,session}
- scitex://plt-figrecipe

Use introspect_* tools to explore the API: introspect_dir("scitex.stats")
"""


def _build_server():
    """Construct the umbrella FastMCP server and mount every peer onto it."""
    server = FastMCP(name="scitex", instructions=_INSTRUCTIONS)

    register_all_tools(server)

    # Annotate tools with the standardized Result envelope schema.
    try:
        from scitex_dev import RESULT_SCHEMA

        for tool in get_tools_sync(server).values():
            if getattr(tool, "output_schema", None) is None:
                tool.output_schema = RESULT_SCHEMA
    except Exception:
        pass  # Non-critical: schema annotation is informational.

    from ._resources import register_resources

    register_resources(server)
    return server


# The server is built LAZILY, on first access to ``scitex._mcp.mcp``.
#
# Building it mounts ~33 peers, each resolved in a bounded daemon thread
# (``_resolve_one_peer_bounded``). A peer that overruns its budget is
# abandoned while its import is still in flight, so subsequent imports run
# concurrently with it. When the build ran at *module import*, every process
# that merely imported ``scitex._mcp`` / ``scitex.mcp_server`` paid that cost
# and that risk — including each of N pytest-xdist workers at collection time,
# where CPU contention pushes healthy-but-slow peer imports (anything pulling
# ``torch``) past the budget. A torch import broken by the resulting import
# race can never be retried in the same process (torch>=2.15 refuses a second
# initialisation), which surfaced as an unrelated test module failing to
# collect in one xdist worker. Importing this module is now side-effect free;
# only consumers that actually need the server (``run_server``, the CLI) build it.
_server = None
_server_lock = threading.Lock()


def get_server():
    """Return the umbrella FastMCP server, building it on first call.

    Returns ``None`` when ``fastmcp`` is not installed.
    """
    global _server
    if not FASTMCP_AVAILABLE:
        return None
    with _server_lock:
        if _server is None:
            _server = _build_server()
    return _server


def __getattr__(name: str):
    # PEP 562: keeps ``from scitex._mcp import mcp`` and ``_mcp.mcp`` working.
    if name == "mcp":
        return get_server()
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


def run_server(
    transport: str = "stdio",
    host: str = "0.0.0.0",
    port: int = 8085,
):
    """Run the unified MCP server with transport selection."""
    if not FASTMCP_AVAILABLE:
        import sys

        logger.error("Requires 'fastmcp' package: pip install fastmcp")
        sys.exit(1)

    mcp = get_server()
    if transport == "stdio":
        mcp.run(transport="stdio")
    elif transport == "sse":
        logger.info("Starting scitex MCP (SSE) on %s:%s", host, port)
        logger.info("Remote: ssh -R %s:localhost:%s remote-host", port, port)
        mcp.run(transport="sse", host=host, port=port)
    elif transport == "http":
        logger.info("Starting scitex MCP (HTTP) on %s:%s", host, port)
        mcp.run(transport="streamable-http", host=host, port=port)
    else:
        raise ValueError(f"Unknown transport: {transport}")


def main():
    """Entry point for the ``scitex-mcp-server`` console script."""
    run_server(transport="stdio")


if __name__ == "__main__":
    main()

# EOF
