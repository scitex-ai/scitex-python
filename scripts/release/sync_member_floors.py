#!/usr/bin/env python3
# File: ./scripts/release/sync_member_floors.py
"""Keep the umbrella's SciTeX member floors at the latest PyPI release.

The umbrella declares its members (``scitex-*``, figrecipe, ...) with ``>=``
floors (scitex-dev release-and-pin doctrine, scitex-python#393). A floor that
lags far behind PyPI lets ``pip install scitex`` keep -- or a resolver pick --
an old member that the released umbrella was never tested against; an exact
``==`` pin is worse, because it actively DOWNGRADES a newer installed member
(scitex 2.30.8 on PyPI downgraded scitex-dev 0.62.30 -> 0.28.0 on
``pip install -U 'scitex[all]'``).

Usage::

    python scripts/release/sync_member_floors.py --check   # exit 1 on drift
    python scripts/release/sync_member_floors.py --check --as-of 2026-12-03T05:00:00+09:00
                                                           # release gate
    python scripts/release/sync_member_floors.py --write   # raise every floor to PyPI latest

``--check`` refuses (exit 1) when any member is exact-pinned, has no floor, or
has a floor older than its PyPI latest, and when PyPI cannot be queried: a
release gate that silently passes on a network error is no gate. ``--write``
rewrites only the version text of each member declaration, preserving
comments, ordering and extras.

``--as-of`` makes the check time-consistent. The release gate passes the
commit time of the release source's last ``pyproject.toml`` change, and
floors are judged against the newest final, unyanked release each member
had published by then. A member released after the floors were written can
no longer refuse a release: v2.30.14 was tagged and then refused because
four members were released during its ~30 min cut->promote->tag window.
A floor that was already stale when it was written still fails, which is
what the gate exists for (2.30.8 shipped floors months behind).
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path
from typing import Callable, Optional

from packaging.version import InvalidVersion, Version

PYPROJECT = Path(__file__).resolve().parents[2] / "pyproject.toml"

# The publishable ecosystem members the umbrella depends on (the set the
# scitex-dev PS-170 audit and tests/integration/test_dependency_floors.py use).
_ECOSYSTEM = r"figrecipe|newb|socialia|crossref-local|openalex-local"
_MEMBER_RE = re.compile(
    r'"(?P<name>scitex-[a-z0-9-]+|' + _ECOSYSTEM + r")"
    r"(?P<extras>\[[^\]]*\])?"
    r"(?P<op>==|>=|~=|<=|<|>|!=)?"
    r'(?P<ver>[0-9][0-9A-Za-z.+\-]*)?"'
)

PypiQuery = Callable[[str], Optional[str]]


def query_pypi_latest(name: str, timeout: float = 20.0) -> Optional[str]:
    """Return PyPI's current latest version of ``name``, or None on failure."""
    url = f"https://pypi.org/pypi/{name}/json"
    try:
        with urllib.request.urlopen(url, timeout=timeout) as response:
            return json.load(response)["info"]["version"]
    except (OSError, ValueError, KeyError):
        return None


def latest_as_of(releases: dict, as_of: datetime) -> Optional[str]:
    """Newest final, unyanked release with a file uploaded at or before ``as_of``.

    ``releases`` is PyPI's JSON ``releases`` mapping (version -> file list).
    """
    eligible = []
    for text, files in releases.items():
        try:
            version = Version(text)
        except InvalidVersion:
            continue
        if version.is_prerelease or version.is_devrelease:
            continue
        uploads = [
            datetime.fromisoformat(f["upload_time_iso_8601"].replace("Z", "+00:00"))
            for f in files
            if not f.get("yanked")
        ]
        if uploads and min(uploads) <= as_of:
            eligible.append(version)
    return str(max(eligible)) if eligible else None


def pypi_query_as_of(as_of: datetime, timeout: float = 20.0) -> PypiQuery:
    """A query returning each member's newest PyPI release as of ``as_of``."""

    def _query(name: str) -> Optional[str]:
        url = f"https://pypi.org/pypi/{name}/json"
        try:
            with urllib.request.urlopen(url, timeout=timeout) as response:
                return latest_as_of(json.load(response)["releases"], as_of)
        except (OSError, ValueError, KeyError):
            return None

    return _query


def find_members(text: str) -> list[re.Match]:
    """Every member declaration in the pyproject text, in file order."""
    return list(_MEMBER_RE.finditer(text))


def resolve_latest(names: set[str], query: PypiQuery) -> dict[str, Optional[str]]:
    """Query PyPI latest for each name concurrently."""
    ordered = sorted(names)
    with ThreadPoolExecutor(max_workers=16) as pool:
        return dict(zip(ordered, pool.map(query, ordered)))


def find_problems(text: str, latest: dict[str, Optional[str]]) -> list[str]:
    """Human-readable problems; an empty list means every floor is current."""
    problems: list[str] = []
    for match in find_members(text):
        name, op, ver = match["name"], match["op"], match["ver"]
        newest = latest.get(name)
        if newest is None:
            problems.append(f"{name}: could not resolve PyPI latest")
        elif op != ">=" or ver is None:
            problems.append(f"{match[0]}: needs a '>=' floor (latest {newest})")
        elif Version(ver) < Version(newest):
            problems.append(f"{match[0]}: floor older than PyPI latest {newest}")
    return problems


def raise_floors(text: str, latest: dict[str, Optional[str]]) -> str:
    """Rewrite every member declaration to ``>=<PyPI latest>``."""

    def _replace(match: re.Match) -> str:
        newest = latest.get(match["name"])
        if newest is None:
            raise RuntimeError(f"no PyPI latest for {match['name']}; refusing")
        if match["op"] == ">=" and Version(match["ver"]) > Version(newest):
            return match[0]  # never lower a floor (e.g. a just-tagged member)
        return f'"{match["name"]}{match["extras"] or ""}>={newest}"'

    return _MEMBER_RE.sub(_replace, text)


def main(argv: Optional[list[str]] = None, query: PypiQuery = query_pypi_latest) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check", action="store_true", help="exit 1 on any stale floor")
    mode.add_argument(
        "--write", action="store_true", help="raise floors to PyPI latest"
    )
    parser.add_argument("--pyproject", type=Path, default=PYPROJECT)
    parser.add_argument(
        "--as-of",
        type=datetime.fromisoformat,
        help="judge floors against the newest releases published at or before "
        "this ISO 8601 time (the release source's last pyproject.toml commit), "
        "not against releases made after the floors were written",
    )
    args = parser.parse_args(argv)
    if args.as_of is not None:
        if args.as_of.tzinfo is None:
            parser.error("--as-of needs a timezone offset")
        if query is query_pypi_latest:
            query = pypi_query_as_of(args.as_of)

    text = args.pyproject.read_text()
    latest = resolve_latest({m["name"] for m in find_members(text)}, query)

    if args.write:
        updated = raise_floors(text, latest)
        args.pyproject.write_text(updated)
        changed = sum(a != b for a, b in zip(text.splitlines(), updated.splitlines()))
        print(f"raised {changed} member declaration line(s) in {args.pyproject}")
        return 0

    problems = find_problems(text, latest)
    for problem in problems:
        print(f"STALE: {problem}", file=sys.stderr)
    if problems:
        print(
            f"{len(problems)} stale member declaration(s); "
            "run: python scripts/release/sync_member_floors.py --write",
            file=sys.stderr,
        )
        return 1
    when = f" as of {args.as_of.isoformat()}" if args.as_of else ""
    print(f"OK: all {len(latest)} member floors are at PyPI latest{when}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

# EOF
