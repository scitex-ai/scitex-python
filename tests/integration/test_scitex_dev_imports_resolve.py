#!/usr/bin/env python3
"""Every name ``src/scitex`` imports from scitex-dev exists in the installed one.

These imports sit inside functions, so a module that scitex-dev has removed is
only noticed when a user runs that command: all of ``scitex docs`` failed that
way after ``scitex_dev.docs`` was gone.
"""

import ast
import importlib
from pathlib import Path

SRC = Path(__file__).resolve().parents[2] / "src" / "scitex"

# Imports that are tried first and have a working fallback beside them.
OPTIONAL: set = set()


def _imports():
    for path in sorted(SRC.rglob("*.py")):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if not isinstance(node, ast.ImportFrom) or node.level:
                continue
            if (node.module or "").split(".")[0] != "scitex_dev":
                continue
            for alias in node.names:
                yield f"{path.relative_to(SRC)}:{node.lineno}", node.module, alias.name


def _missing(module, name):
    try:
        found = importlib.import_module(module)
    except ImportError:
        return True
    if hasattr(found, name):
        return False
    try:
        importlib.import_module(f"{module}.{name}")
    except ImportError:
        return True
    return False


def test_every_import_from_scitex_dev_resolves():
    # Arrange
    wanted = list(_imports())
    # Act
    broken = [
        f"{where}: from {module} import {name}"
        for where, module, name in wanted
        if (module, name) not in OPTIONAL and _missing(module, name)
    ]
    # Assert
    assert broken == []


# EOF
