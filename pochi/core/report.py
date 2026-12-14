"""The Sunday report to the boss, the health warnings in it, and download milestones."""
from __future__ import annotations

import contextlib
import shutil
import time
from collections import Counter
from datetime import date
from pathlib import Path

from .errors import display
from .metrics import clip, gb, new_sites, overall, summarize

REPORT_WEEKDAY, REPORT_HOUR = 6, 20   # Sunday, 8 pm (the Pi's local time)
COOKIE_WARN_S = 7 * 86400
SD_WARN_PCT, RAM_WARN_BYTES, TEMP_WARN_C = 85, 300_000_000, 70.0
MILESTONES = (100, 500, 1_000, 2_500, 5_000, 10_000, 25_000, 50_000, 100_000, 250_000, 500_000, 1_000_000)


def _day(t: float) -> str:
    lt = time.localtime(t)
    return f"{time.strftime('%b', lt)} {lt.tm_mday}"


def _name(site: str) -> str:
    return "Other sites" if site == "generic" else display(site)


def _hours(seconds: float) -> str:
    return f"{seconds / 3600:.1f} h" if seconds >= 3600 else f"{seconds / 60:.0f} min"


def weekly_report(rows, previous, start: float, end: float, warnings: list[str]) -> str:
    """Short lines so nothing wraps on a phone."""
    lines = [f"📊 Pochi's week · {_day(start)} – {_day(end)}", ""]
    if not rows:
        lines.append("No links this week 💤")
    else:
        n, ok = len(rows), sum(1 for r in rows if r["ok"])
        delta = n - len(previous)
        lines.append(f"🔗 {n} link{'s' if n != 1 else ''} · {ok} worked ({round(100 * ok / n)}%)")
        lines.append(f"📈 {delta} more than last week" if delta > 0 else
                     f"📉 {-delta} fewer than last week" if delta < 0 else "➖ Same as last week")
        summary = summarize(rows)
        _, _, avg, _ = overall(summary)
        if ok:
            lines.append(f"⏱️ Avg {avg:.0f} s per link")
        lines.append(f"🕒 Worked {_hours(sum(r['total_s'] or 0 for r in rows))} in total")
        lines += ["", "🏆 Busiest"] + [clip(f"  {i}. {_name(s.site)} · {s.jobs}") for i, s in enumerate(summary[:3], 1)]
        timed = sorted((s for s in summary if s.ok), key=lambda s: s.avg_s)
        if timed:
            lines.append(clip(f"⚡ Fastest: {_name(timed[0].site)} ({timed[0].avg_s:.0f} s)"))
            lines.append(clip(f"🐢 Slowest: {_name(timed[-1].site)} ({timed[-1].avg_s:.0f} s)"))
        lines += ["", f"📦 {gb(sum(r['bytes_in'] or 0 for r in rows))} in · {gb(sum(r['bytes_out'] or 0 for r in rows))} sent",
                  f"🗜️ {sum(1 for r in rows if r['compressed'])} squished · {sum(1 for r in rows if r['cache_hit'])} from cache"]
        problems = Counter(r["error"] for r in rows if not r["ok"] and r["error"])
        if problems:
            lines += ["", "❌ Top problems"] + [clip(f"  {c}× {e}") for e, c in problems.most_common(3)]
        sites = new_sites(rows)
        if sites:
            lines += ["", "🛸 New sites"] + [clip(f"  {d} · {c}× ({w} ok)") for d, c, w in sites[:5]]
    if warnings:
        lines += ["", "⚠️ Heads up"] + [clip(f"  {w}") for w in warnings]
    return "\n".join(lines)


def due_week_key(t: float) -> str | None:
    """'2026-W50' during Sunday 8-9 pm (local), so the report goes out once that week; otherwise None."""
    lt = time.localtime(t)
    if lt.tm_wday != REPORT_WEEKDAY or lt.tm_hour != REPORT_HOUR:
        return None
    year, week, _ = date(lt.tm_year, lt.tm_mon, lt.tm_mday).isocalendar()
    return f"{year}-W{week:02d}"


def health_warnings(now: float, cookie_expiry: dict, sd_used_pct: float | None, ram_free_bytes: int | None,
                    temp_c: float | None) -> list[str]:
    out = []
    for site, exp in cookie_expiry.items():
        if exp and exp - now < COOKIE_WARN_S:
            days = int((exp - now) // 86400)
            out.append(f"{display(site)} cookie expired" if exp <= now
                       else f"{display(site)} cookie: {days} day{'s' if days != 1 else ''} left")
    if sd_used_pct is not None and sd_used_pct >= SD_WARN_PCT:
        out.append(f"SD card {sd_used_pct:.0f}% full")
    if ram_free_bytes is not None and ram_free_bytes < RAM_WARN_BYTES:
        out.append(f"RAM disk: {ram_free_bytes / 1e6:.0f} MB free")
    if temp_c is not None and temp_c >= TEMP_WARN_C:
        out.append(f"Pi at {temp_c:.0f}°C")
    return out


USER_MILESTONES = (10, 50, 100, 250, 500, 1_000, 2_500, 5_000, 10_000, 25_000, 50_000, 100_000)


def milestone_crossed(before: int, after: int, steps=MILESTONES) -> int | None:
    hit = [m for m in steps if before < m <= after]
    return hit[-1] if hit else None


# ---- gathering (the Pi's own numbers) --------------------------------------------------------------
DAY = 86400


def cpu_temp() -> float | None:
    try:
        return int(Path("/sys/class/thermal/thermal_zone0/temp").read_text().strip()) / 1000
    except (OSError, ValueError):
        return None


def used_pct(path: Path) -> float | None:
    try:
        u = shutil.disk_usage(path)
        return 100 * u.used / u.total
    except OSError:
        return None


def free_bytes(path: Path) -> int | None:
    try:
        return shutil.disk_usage(path).free
    except OSError:
        return None


async def build_weekly(settings, db, now: float) -> str:
    """The report for the 7 days before 'now' (also what /report shows)."""
    from ..guards.cookies import COOKIE_SITES, parse_cookie_file
    week = await db.metrics_since(now - 7 * DAY)
    previous = [r for r in await db.metrics_since(now - 14 * DAY) if r["finished_at"] < now - 7 * DAY]
    expiry = {}
    for site in COOKIE_SITES:
        path = settings.cookie_path(site)
        with contextlib.suppress(Exception):
            expiry[site] = parse_cookie_file(path.read_bytes()).session_expires if path.exists() else None
    warnings = health_warnings(now, expiry, used_pct(settings.data_dir), free_bytes(settings.ram_scratch), cpu_temp())
    return weekly_report(week, previous, now - 7 * DAY, now, warnings)
