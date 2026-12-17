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


def format_perf(summary: list[SiteSummary], days: int, sites=None) -> str:
    """Two short lines per site (a third for squished / cache), all sites together first. Fits a phone."""
    if not summary:
        return f"📈 Performance · last {days} days\n\nNo jobs yet."
    lines = [f"📈 Performance · last {days} days", ""]
    lines += _block("🌐 All sites", *overall(summary), [])
    for s in summary:
        extra = ([f"{s.compressed} squished"] if s.compressed else []) + \
                ([f"{s.cache_hits} from cache"] if s.cache_hits else [])
        lines.append("")
        lines += _block("Other sites" if s.site == "generic" else display(s.site), s.jobs, s.ok, s.avg_s,
                        s.slowest_s, extra)
    if sites:
        lines += ["", "🛸 Other sites seen"] + [clip(f"  {d} · {n}× ({ok} ok)") for d, n, ok in sites[:10]]
    return "\n".join(lines)


def broken_alert(site: str, recent_newest_first) -> str | None:
    """⚠️ The boss's alert when a site keeps failing: which site, the last reason, and what to do."""
    rs = list(recent_newest_first)[:BROKEN_AFTER]
    if len(rs) < BROKEN_AFTER or any(r["ok"] for r in rs):
        return None
    reason = rs[0]["error"] or "no reason recorded"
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
