"""Pochi's own performance numbers.

Every finished job leaves one small record: site, job type, worked or not (and why not, in plain words),
seconds spent downloading / processing / uploading, size in and out, squished or not, cache hit or not.
No links and no user IDs - only the domain, and only for sites without their own downloader.
Records are kept 90 days and feed /perf, the weekly report and the "site looks broken" alert."""
from __future__ import annotations

import statistics
import time
from dataclasses import dataclass
from typing import Callable

from .errors import display

RETENTION_DAYS = 90
BROKEN_AFTER = 3     # this many failures in a row for one site -> tell the boss

GROUPS = {"downloading": "download_s", "recording": "download_s", "processing": "process_s",
          "compressing": "process_s", "sending": "upload_s", "sending_photo": "upload_s",
          "sending_audio": "upload_s", "sending_document": "upload_s"}


class StageTimer:
    """Adds up how long a job spends in each step (checking/queue time isn't counted)."""

    def __init__(self, clock: Callable[[], float] = time.monotonic):
        self.clock = clock
        self._sums = {"download_s": 0.0, "process_s": 0.0, "upload_s": 0.0}
        self._current: str | None = None
        self._since = clock()
        self.compressed = False

    def enter(self, stage: str) -> None:
        self.stop()
        self._current, self._since = stage, self.clock()
        if stage == "compressing":
            self.compressed = True

    def stop(self) -> None:
        if self._current in GROUPS:
            self._sums[GROUPS[self._current]] += self.clock() - self._since
        self._current = None

    def totals(self) -> dict[str, float]:
        return {k: round(v, 1) for k, v in self._sums.items()}


@dataclass
class SiteSummary:
    site: str
    jobs: int
    ok: int
    avg_s: float          # jobs that worked, end to end
    slowest_s: float
    cache_hits: int
    compressed: int
    bytes_in: int
    bytes_out: int

    @property
    def success_pct(self) -> int:
        return round(100 * self.ok / self.jobs) if self.jobs else 0


def summarize(rows) -> list[SiteSummary]:
    by_site: dict[str, list] = {}
    for r in rows:
        by_site.setdefault(r["site"], []).append(r)
    out = []
    for site, rs in by_site.items():
        times = [r["total_s"] for r in rs if r["ok"]]
        out.append(SiteSummary(site, len(rs), sum(1 for r in rs if r["ok"]),
                               round(statistics.fmean(times), 1) if times else 0.0, max(times, default=0.0),
                               sum(1 for r in rs if r["cache_hit"]), sum(1 for r in rs if r["compressed"]),
                               sum(r["bytes_in"] or 0 for r in rs), sum(r["bytes_out"] or 0 for r in rs)))
    return sorted(out, key=lambda s: (-s.jobs, s.site))


def new_sites(rows) -> list[tuple[str, int, int]]:
    """(domain, times used, times it worked) for sites with no downloader of their own."""
    seen: dict[str, list[int]] = {}
    for r in rows:
        if r["domain"]:
            n = seen.setdefault(r["domain"], [0, 0])
            n[0] += 1
            n[1] += 1 if r["ok"] else 0
    return sorted(((d, n[0], n[1]) for d, n in seen.items()), key=lambda x: (-x[1], x[0]))


def looks_broken(recent_newest_first) -> bool:
    rs = list(recent_newest_first)[:BROKEN_AFTER]
    return len(rs) == BROKEN_AFTER and not any(r["ok"] for r in rs)


def _secs(s: float) -> str:
    return f"{s:.0f} s" if s < 90 else f"{s / 60:.1f} min"


def gb(n: int) -> str:
    return f"{n / 1e9:.2f} GB" if n >= 1e9 else f"{n / 1e6:.0f} MB"


PHONE = 34   # characters that fit on one line of a phone with big text


def clip(text: str, width: int = PHONE) -> str:
    """Shorten a line so it doesn't wrap on a phone."""
    return text if len(text) <= width else text[:width - 1].rstrip(" ,.;:-") + "…"


def _block(name: str, jobs: int, ok: int, avg: float, slowest: float, extra: list[str]) -> list[str]:
    pct = round(100 * ok / jobs) if jobs else 0
    lines = [f"{name} · {jobs} job{'s' if jobs != 1 else ''} · {pct}% ok"]
    lines.append(f"  avg {_secs(avg)} · slowest {_secs(slowest)}" if ok else "  nothing worked")
    if extra:
        lines.append("  " + " · ".join(extra))
    return lines


def overall(summary: list[SiteSummary]) -> tuple[int, int, float, float]:
    """(jobs, worked, average seconds over every job that worked, slowest) for all sites together."""
    jobs, ok = sum(s.jobs for s in summary), sum(s.ok for s in summary)
    avg = sum(s.avg_s * s.ok for s in summary) / ok if ok else 0.0
    return jobs, ok, avg, max((s.slowest_s for s in summary), default=0.0)


# --- /perf: grouped, one line per site, a mark for how it's doing (fits a phone) ----------------------
SITES = {   # site key -> (emoji, name on /perf)
    "instagram": ("📸", "Instagram"), "x": ("𝕏", "X"), "twitter": ("𝕏", "X"), "facebook": ("📘", "Facebook"),
    "live": ("🔴", "Lives"), "youtube": ("▶️", "YouTube"), "tiktok": ("🎵", "TikTok"), "chan": ("🍀", "4chan"),
    "local": ("✂️", "Edits"), "reddit": ("🟧", "Reddit"), "torrent": ("🏴‍☠️", "Torrents"),
    "generic": ("🌐", "Other sites"), "erome": ("💗", "Erome"), "twitch_clips": ("🟪", "Twitch"),
}
ALIASES = {"insta": "instagram", "ig": "instagram", "twitter": "x", "lives": "live", "edit": "local",
           "edits": "local", "trim": "local", "torrents": "torrent", "other": "generic", "others": "generic",
           "4chan": "chan", "twitch": "twitch_clips", "yt": "youtube"}
WATCH_BELOW, OK_FROM, CALL_OUT_FROM = 75, 90, 3   # ❌ under 75%, ✅ from 90%; called out from 3 tries


def site_label(site: str) -> str:
    emoji, name = SITES.get(site, ("🔹", display(site)))
    return f"{emoji} {name}"


def site_key(word: str) -> str | None:
    """'/perf reddit', '/perf insta', '/perf edits' → the site's key (None if it isn't one)."""
    w = word.strip().lower()
    if w in SITES:
        return w
    if w in ALIASES:
        return ALIASES[w]
    return next((k for k, (_, name) in SITES.items() if name.lower() == w), None)


def mark(pct: int) -> str:
    return "✅" if pct >= OK_FROM else "⚠️" if pct >= WATCH_BELOW else "❌"


def _long(s: float) -> str:
    """64 → '64 s', 210 → '3.5 min', 6180 → '1 h 43 min'."""
    if s >= 3600:
        h, m = divmod(round(s / 60), 60)
        return f"{h} h {m} min" if m else f"{h} h"
    return _secs(s)


def busiest(rows) -> tuple[int, int]:
    """(most jobs in one day, most in one hour), by when they finished (the Pi's local time)."""
    import collections
    times = [time.localtime(r["finished_at"]) for r in rows if r.get("finished_at")]
    if not times:
        return 0, 0
    days = collections.Counter(time.strftime("%Y-%m-%d", t) for t in times)
    hours = collections.Counter(time.strftime("%Y-%m-%d %H", t) for t in times)
    return max(days.values()), max(hours.values())


def plain_name(domain: str) -> str:
    """es.pinterest.com → 'Pinterest', www.njav.com → 'Njav': just the site's name, never a link."""
    parts = [p for p in domain.lower().split(".") if p]
    if len(parts) > 2 and (len(parts[0]) <= 3 or parts[0] in ("www", "mobile")):
        parts = parts[1:]
    return (parts[-2] if len(parts) >= 2 else parts[0]).capitalize()


def _names_lines(prefix: str, names: list[str]) -> list[str]:
    """'✅ Bunkr, Pinterest, …' wrapped to a phone, the next lines indented under the names."""
    lines, line = [], prefix
    for n in names:
        piece = (", " if line != prefix else " ") + n
        if len(line) + len(piece) > PHONE and line != prefix:
            lines.append(line + ",")
            line = "   " + n
        else:
            line += piece
    return lines + [line]


def format_perf(summary: list[SiteSummary], days: int, sites=None, rows=None) -> str:
    if not summary:
        return f"📈 Last {days} days\n\nNo downloads yet."
    jobs, ok, avg, slowest = overall(summary)
    pct = round(100 * ok / jobs) if jobs else 0
    lines = [f"📈 Last {days} days · {jobs} download{'s' if jobs != 1 else ''}",
             f"{mark(pct)} {pct}% worked · ⏱️ {_secs(avg)} average"]
    if rows:
        day, hour = busiest(rows)
        if day:
            lines.append(f"📅 Busiest: {day} in a day · {hour} in an hour")
    def line(s: SiteSummary) -> str:
        return clip(f"{site_label(s.site)} · {s.jobs} · {s.success_pct}% {mark(s.success_pct)}")
    bad = [s for s in summary if s.success_pct < WATCH_BELOW and s.jobs >= CALL_OUT_FROM]
    good = [s for s in summary if s not in bad]
    if good:
        lines += ["", "🏆 Most used"] + [line(s) for s in good]
    if bad:
        lines += ["", "🚨 Needs a look"] + [line(s) for s in bad]
    worst = max(summary, key=lambda s: s.slowest_s)
    extras = []
    if worst.slowest_s:
        extras.append(f"🐢 Slowest: {SITES.get(worst.site, ('', display(worst.site)))[1]} {_long(worst.slowest_s)}")
    squished, cached = sum(s.compressed for s in summary), sum(s.cache_hits for s in summary)
    if squished or cached:
        extras.append(" · ".join(([f"🗜️ {squished} squished"] if squished else [])
                                 + ([f"♻️ {cached} reused"] if cached else [])))
    if extras:
        lines += [""] + [clip(e) for e in extras]
    if sites:
        worked, failed = {}, {}
        for domain, n, n_ok in sites:
            (worked if n_ok else failed)[plain_name(domain)] = True
        lines += ["", "🛸 Other sites she tried"]
        if worked:
            lines += _names_lines("✅", sorted(worked)[:10])
        if failed:
            lines += _names_lines("❌", sorted(failed)[:10])
    return "\n".join(lines)


def format_site_perf(site: str, rows, days: int) -> str:
    """/perf reddit: one site up close (how often, how well, busiest moments, the last problem)."""
    rs = [r for r in rows if r["site"] == site or (site == "x" and r["site"] == "twitter")]
    head = f"{site_label(site)} · last {days} days"
    if not rs:
        return f"{head}\n\nNo downloads yet."
    jobs, ok = len(rs), sum(1 for r in rs if r["ok"])
    pct = round(100 * ok / jobs)
    lines = [head, "", f"📊 {jobs} tries · {ok} worked ({pct}%) {mark(pct)}"]
    times = [r["total_s"] for r in rs if r["ok"]]
    if times:
        lines.append(f"⏱️ {_secs(statistics.fmean(times))} average · 🐢 {_long(max(times))} slowest")
    day, hour = busiest(rs)
    if day:
        lines.append(f"📅 Busiest: {day} in a day · {hour} in an hour")
    squished, cached = sum(1 for r in rs if r["compressed"]), sum(1 for r in rs if r["cache_hit"])
    if squished or cached:
        lines.append(" · ".join(([f"🗜️ {squished} squished"] if squished else [])
                                + ([f"♻️ {cached} reused"] if cached else [])))
    failed = [r for r in rs if not r["ok"] and r.get("error")]
    if failed:
        last = max(failed, key=lambda r: r.get("finished_at") or 0)
        lines.append(clip(f"💬 Last problem: {last['error']}", PHONE * 2))
    return "\n".join(lines)


def broken_alert(site: str, recent_newest_first) -> str | None:
    """⚠️ The boss's alert when a site keeps failing: which site, the last reason, and what to do."""
    rs = list(recent_newest_first)[:BROKEN_AFTER]
    if len(rs) < BROKEN_AFTER or any(r["ok"] for r in rs):
        return None
    reason = rs[0]["error"] or "no reason recorded"
    if reason == "Instagram account paused" or "session expired" in reason:   # ⏸️ on purpose / already told
        return None
    if site == "generic":   # unknown sites: only one site failing over and over is worth a word
        domains = {r["domain"] for r in rs}
        if len(domains) != 1 or not next(iter(domains)):
            return None
        return (f"⚠️ {next(iter(domains))} failed {BROKEN_AFTER} times in a row (last: {reason}).\n"
                "It's a site Pochi has no special support for, so there's usually nothing to fix. "
                "/update can help if the download tools learn it later.")
    if site == "torrent":
        return (f"⚠️ Torrents failed {BROKEN_AFTER} times in a row (last: {reason}).\n"
                "Check Seedr with /seedr (space, token), then try /update.")
    fix = "Try /update (the site may have changed)"
    if site in ("instagram", "twitter", "reddit"):
        fix += "; if it says login, send fresh cookies with /cookies"
    return (f"⚠️ {display(site)} failed {BROKEN_AFTER} times in a row (last: {reason}).\n"
            f"{fix}. If it keeps happening, /perf shows the details.")
