"""Catch a name used but never imported or defined (e.g. a function used only inside a button handler).
Compiling and importing don't catch those - they only blow up when someone taps the button."""
import ast
import builtins
from pathlib import Path

import pytest

MODULE_GLOBALS = {"__file__", "__name__", "__doc__", "__spec__", "__package__"}
FILES = sorted(p for p in Path("vid_down").rglob("*.py") if "__pycache__" not in p.parts)


def defined_names(tree) -> set[str]:
    names = set(dir(builtins)) | MODULE_GLOBALS
    for node in ast.walk(tree):
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            names |= {(a.asname or a.name).split(".")[0] for a in node.names}
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            names.add(node.name)
        elif isinstance(node, ast.Name) and isinstance(node.ctx, (ast.Store, ast.Del)):
            names.add(node.id)
        elif isinstance(node, ast.arg):
            names.add(node.arg)
        elif isinstance(node, ast.ExceptHandler) and node.name:
            names.add(node.name)
        elif isinstance(node, ast.Global):
            names |= set(node.names)
    return names


@pytest.mark.parametrize("path", FILES, ids=str)
def test_no_undefined_names(path):
    tree = ast.parse(path.read_text(encoding="utf-8"))
    defined = defined_names(tree)
    used = {n.id for n in ast.walk(tree) if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load)}
    assert sorted(used - defined) == []
