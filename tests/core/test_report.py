"""The Sunday report to the boss, the health warnings in it, and download milestones."""
import time

from vid_down.core.report import due_week_key, health_warnings, milestone_crossed, weekly_report


def row(site, total, ok=True, **kw):
    base = dict(site=site, kind="link", ok=int(ok), total_s=total, download_s=1, process_s=0, upload_s=1,
                bytes_in=100_000_000, bytes_out=80_000_000, compressed=0, cache_hit=0, files=1, error=None,
                domain=None, finished_at=0)
    base.update(kw)
    return base


def local(y, mo, d, h, mi=0):
    return time.mktime((y, mo, d, h, mi, 0, 0, 0, -1))


def test_report_has_the_week_in_numbers():
    week = [row("instagram", 18)] * 3 + [row("x", 12)] * 2 + [row("facebook", 41)] + \
           [row("x", 5, ok=False, error="post deleted or private")] + \
           [row("generic", 7, domain="vimeo.com", compressed=1, cache_hit=1)]
    text = weekly_report(week, previous=[row("x", 1)] * 3, start=local(2026, 12, 4, 20), end=local(2026, 12, 10, 20),
                         warnings=["X cookie expires in 5 days"])
    assert "Pochi's week" in text and "Dec 4" in text and "Dec 10" in text
    assert "8 links" in text and "7 worked (88%)" in text and "📈 5 more than last week" in text
    assert "🏆 Busiest\n  1. Instagram · 3\n  2. X · 3" in text
    assert "Fastest: Other sites" in text or "Fastest: X" in text
    assert "Slowest: Facebook (41 s)" in text
    assert "  1× post deleted or private" in text and "  vimeo.com · 1× (1 ok)" in text
    assert "1 squished" in text and "1 from cache" in text
    assert "⚠️ Heads up\n  X cookie expires in 5 days" in text


def test_quiet_week():
    text = weekly_report([], previous=[], start=0, end=7 * 86400, warnings=[])
    assert "No links this week" in text and "Heads up" not in text


def test_report_is_due_once_on_sunday_at_8_pm():
    assert due_week_key(local(2026, 12, 13, 20, 5)) == "2026-W50"      # Sunday 20:05
    assert due_week_key(local(2026, 12, 13, 19, 59)) is None
    assert due_week_key(local(2026, 12, 14, 20, 5)) is None             # Monday


def test_health_warnings():
    now = 1_000_000.0
    w = health_warnings(now, cookie_expiry={"x": now + 5 * 86400, "reddit": now + 100 * 86400, "instagram": None},
                        sd_used_pct=91, ram_free_bytes=150_000_000, temp_c=74.0)
    assert "X cookie: 5 days left" in w and any("SD card 91% full" in x for x in w)
    assert any("RAM disk" in x for x in w) and any("74°C" in x for x in w) and not any("Reddit" in x for x in w)
    assert health_warnings(now, {}, 40, 2_000_000_000, 50.0) == []


def test_milestones():
    assert milestone_crossed(999, 1000) == 1000
    assert milestone_crossed(1000, 1001) is None
    assert milestone_crossed(9990, 10_050) == 10_000


import pytest  # noqa: E402

from helpers import settings  # noqa: E402
from vid_down.storage.db import Database  # noqa: E402


@pytest.mark.anyio
async def test_build_weekly_from_the_database(tmp_path):
    from vid_down.core.report import build_weekly
    db = await Database.open(tmp_path / "w.db")
    now = 2_000_000_000.0
    await db.metric_add(row("x", 12, finished_at=now - 3600))                 # this week
    await db.metric_add(row("x", 12, finished_at=now - 8 * 86400))            # last week
    await db.metric_add(row("x", 12, finished_at=now - 20 * 86400))           # older: ignored
    text = await build_weekly(settings(tmp_path), db, now)
    await db.close()
    assert "1 link ·" in text and "Same as last week" in text
