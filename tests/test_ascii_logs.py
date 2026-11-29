"""Log messages use plain ASCII so every terminal (and journald) shows them correctly."""
import ast
import pathlib

PKG = pathlib.Path(__file__).resolve().parent.parent / "vid_down"


def test_log_calls_are_ascii():
    bad = []
    for path in PKG.rglob("*.py"):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                    and node.func.attr in ("debug", "info", "warning", "error", "exception", "critical")
                    and isinstance(node.func.value, ast.Name) and node.func.value.id in ("log", "logging")):
                for arg in node.args[:1]:
                    for sub in ast.walk(arg):
                        if isinstance(sub, ast.Constant) and isinstance(sub.value, str) and not sub.value.isascii():
                            bad.append(f"{path.name}:{node.lineno}: {sub.value[:60]!r}")
    assert bad == []


def test_remux_description_is_ascii():
    from vid_down.processors.audio import DUP_LEFT, AudioPlan
    from vid_down.processors.probe import ProbeInfo
    info = ProbeInfo("h264", "aac", 1.0, 1, 1, 1, "mp4", channels=2, abitrate=128000, pix_fmt="yuv420p")
    assert AudioPlan(False, DUP_LEFT, "sound on one side only").describe(info).isascii()
    assert AudioPlan(True, None, "x").describe(info).isascii()
