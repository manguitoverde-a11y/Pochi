"""Turning tool output into a percentage, and not updating Telegram too often."""
from __future__ import annotations

import re
import time
from typing import Callable

_YTDLP = re.compile(r"^\[download\]\s+(\d+(?:\.\d+)?)%")
_FFMPEG = re.compile(r"^out_time_(?:us|ms)=(\d+)$")


def parse_ytdlp_progress(line: str) -> float | None:
    m = _YTDLP.match(line.strip())
    return float(m.group(1)) if m else None


def parse_ffmpeg_progress(line: str, duration: float | None) -> float | None:
    """ffmpeg -progress prints out_time_us (and out_time_ms, which is also microseconds)."""
    m = _FFMPEG.match(line.strip())
    if not m or not duration:
        return None
    return max(0.0, min(100.0, int(m.group(1)) / 1e6 / duration * 100))


class Throttle:
    """Let an update through at most every interval_s, and only if it moved at least min_step points."""

    def __init__(self, interval_s: float = 3.0, min_step: float = 3.0, clock: Callable[[], float] = time.monotonic):
        self.interval, self.step, self.clock = interval_s, min_step, clock
        self.last_t: float | None = None
        self.last_pct = -100.0

    def ready(self, pct: float) -> bool:
        now = self.clock()
        if self.last_t is not None and now - self.last_t < self.interval:
            return False
        if abs(pct - self.last_pct) < self.step:
            return False
        self.last_t, self.last_pct = now, pct
        return True
