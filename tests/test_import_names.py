"""Every `from .x import name` inside Pochi names something that exists, checked without importing the
Telegram code (aiogram isn't installed everywhere, so a moved name could otherwise slip through)."""
import ast
import importlib
from pathlib import Path

THIRD_PARTY = {"aiogram", "discord"}
ROOT = Path(__file__).resolve().parents[1] / "pochi"


def _module_name(path: Path, level: int, module: str | None) -> str:
    parts = list(path.relative_to(ROOT.parent).with_suffix("").parts)
    base = parts[:-level] if level else []
    return ".".join(base + ([module] if module else []))


def test_every_internal_import_names_something_real():
    missing = []
    for path in ROOT.rglob("*.py"):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if not isinstance(node, ast.ImportFrom) or not node.level:
                continue
            target = _module_name(path, node.level, node.module)
            try:
                mod = importlib.import_module(target)
            except ModuleNotFoundError as e:     # needs aiogram or discord.py: that module is checked on CI
                if e.name and e.name.split(".")[0] in THIRD_PARTY:
                    continue
                raise
            for alias in node.names:
                if alias.name == "*" or hasattr(mod, alias.name):
                    continue
                try:
                    importlib.import_module(f"{target}.{alias.name}")   # a submodule
                except ModuleNotFoundError as e:
                    if not (e.name and e.name.split(".")[0] in THIRD_PARTY):
                        missing.append(f"{path.relative_to(ROOT.parent)}: {target}.{alias.name}")
                except ImportError:
                    missing.append(f"{path.relative_to(ROOT.parent)}: {target}.{alias.name}")
    assert missing == []
