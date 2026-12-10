"""The plain-words startup summary printed to the console (ASCII only - the Pi terminal mangles the rest)."""
from __future__ import annotations

import shutil
from pathlib import Path

DAY = 86400


def cookie_line(site: str, expires: float | None, present: bool, now: float) -> str:
    if not present:
        return f"{site} cookie: missing (runs without login)"
    if expires is None:
        return f"{site} cookie: OK"
    if expires <= now:
        return f"{site} cookie: EXPIRED - send a new one with /cookies"
    days = int((expires - now) // DAY)
    return f"{site} cookie: OK, expires in {days} day{'s' if days != 1 else ''}"


def ram_line(ram: Path, overflow: Path, writable: bool) -> str:
    if not writable:
        return f"RAM disk: NOT AVAILABLE - working on the SD card ({overflow})"
    free = shutil.disk_usage(ram).free / 1e9
    return f"RAM disk OK ({free:.1f} GB free)"


def startup_lines(bot: str, users: int, cookies: list[str], ram: str, channel: str | None) -> list[str]:
    bar = "-" * 52
    if channel:
        import unicodedata
        channel = unicodedata.normalize("NFKD", channel).encode("ascii", "ignore").decode().strip() or "(linked)"
    return [bar,
            f"  Pochi (vid-down v2) is online as {bot}",
            f"  {users} users can use the bot",
            *(f"  {c}" for c in cookies),
            f"  {ram}",
            f"  Share channel: {channel or 'none linked'}",
            "  Ready - waiting for links. (Ctrl+C to stop)",
            bar]
