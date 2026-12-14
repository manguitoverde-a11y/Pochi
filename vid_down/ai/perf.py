"""How hard the AI works the Pi: response time and CPU use per answer, with running averages for pochi-logs."""
from __future__ import annotations

from pathlib import Path


def read_cpu(stat: Path = Path("/proc/stat")) -> tuple[int, int]:
    """(busy, total) CPU time of the whole Pi so far (0, 0 if it can't be read)."""
    try:
        fields = [int(x) for x in stat.read_text().splitlines()[0].split()[1:]]
    except (OSError, ValueError, IndexError):
        return 0, 0
    idle = fields[3] + (fields[4] if len(fields) > 4 else 0)   # idle + waiting for disk
    total = sum(fields[:8])
    return total - idle, total


def cpu_percent(start: tuple[int, int], end: tuple[int, int]) -> int:
    """How busy the Pi's CPU was between two readings (all 4 cores together), 0–100."""
    busy, total = end[0] - start[0], end[1] - start[1]
    return round(100 * busy / total) if total > 0 else 0


class AiPerf:
    """Running averages per kind ('chat', 'lines'): seconds and CPU % while the model was thinking."""

    def __init__(self):
        self._sum: dict[str, list[float]] = {}

    def record(self, kind: str, seconds: float, cpu: int) -> None:
        s = self._sum.setdefault(kind, [0.0, 0.0, 0])
        s[0] += seconds
        s[1] += cpu
        s[2] += 1

    def avg(self, kind: str) -> tuple[float, int, int]:
        """(average seconds, average CPU %, how many)."""
        s = self._sum.get(kind)
        if not s or not s[2]:
            return 0.0, 0, 0
        return s[0] / s[2], round(s[1] / s[2]), int(s[2])
