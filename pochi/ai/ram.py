"""🧠💾 The AI's memory limit. A model may use at most MAX_SHARE of the Pi's RAM, and RESERVE always stays free
for Pochi herself (downloads, ffmpeg, the bot), so a big model is skipped with a reason instead of the Pi
running out of memory (the kernel then kills something: "signal: killed")."""
from __future__ import annotations

from pathlib import Path

MAX_SHARE = 0.5              # of the Pi's total RAM, for the model
RESERVE = 1_500_000_000      # always left free for everything else
OVERHEAD = 1.25              # a model needs a bit more than its file size once loaded
CONTEXT = 1024               # her prompts and lines are short: a small context window saves a lot of RAM


def _meminfo(key: str, path: Path = Path("/proc/meminfo")) -> int:
    try:
        for line in path.read_text().splitlines():
            if line.startswith(f"{key}:"):
                return int(line.split()[1]) * 1024
    except (OSError, ValueError, IndexError):
        pass
    return 0


def total_ram() -> int:
    return _meminfo("MemTotal")


def free_ram() -> int:
    return _meminfo("MemAvailable")


def _gb(n: float) -> str:
    return f"{n / 1e9:.1f} GB"


def why_not(model_bytes: int, free: int | None = None, total: int | None = None) -> str | None:
    """None if a model of this size can be loaded now, else why not (in plain words)."""
    if not model_bytes:
        return None   # size unknown: let Ollama try
    free = free_ram() if free is None else free
    total = total_ram() if total is None else total
    need = model_bytes * OVERHEAD
    if total and need > total * MAX_SHARE:
        return f"too big for this Pi (needs ~{_gb(need)}, the AI may use {_gb(total * MAX_SHARE)})"
    if free and need > free - RESERVE:
        return f"not enough memory free right now (needs ~{_gb(need)}, {_gb(max(0, free - RESERVE))} free)"
    return None
