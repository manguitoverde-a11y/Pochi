"""The boss reads these on a phone: no line should wrap (about 34 characters fits a phone with big text)."""
import calendar

from vid_down.bot.status import StatusSnapshot, format_status
from vid_down.core.metrics import format_perf, new_sites, summarize
from vid_down.core.report import weekly_report
from vid_down.core.updater import UpdateResult, update_reply
from vid_down.guards.instagram import IgStatus

PHONE = 34


def row(site, total, ok=True, compressed=False, cache=False, domain=None, error=None):
    return {"site": site, "total_s": total, "ok": ok, "compressed": compressed, "cache_hit": cache,
            "bytes_in": 9_000_000, "bytes_out": 8_000_000, "domain": domain, "error": error, "finished_at": 0}


ROWS = ([row("instagram", 25)] * 20 + [row("instagram", 102)] + [row("twitter", 15)] * 9
        + [row("twitter", 84, compressed=True)] + [row("facebook", 8)] * 5
        + [row("facebook", 11, ok=False, error="The download failed")] + [row("youtube", 32, cache=True)] * 4
        + [row("youtube", 84, ok=False, compressed=True, error="Too long even compressed")]
        + [row("generic", 8, domain="es.pinterest.com")])


def fits(text):
    long = [l for l in text.splitlines() if len(l) > PHONE]
    assert not long, long


def test_perf_fits_a_phone():
    fits(format_perf(summarize(ROWS), 7, new_sites(ROWS)))


def test_perf_starts_with_all_sites_together():
    text = format_perf(summarize([row("x", 10), row("x", 30), row("facebook", 20, ok=False)]), 7)
    lines = text.splitlines()
    assert lines[2] == "🌐 All sites · 3 jobs · 67% ok"
    assert lines[3] == "  avg 20 s · slowest 30 s"        # average over every job that worked


def test_perf_site_lines():
    text = format_perf(summarize([row("twitter", 15), row("twitter", 84, compressed=True)]), 7)
    assert "X · 2 jobs · 100% ok\n  avg 50 s · slowest 84 s\n  1 squished" in text


def test_slow_sites_still_fit():
    fits(format_perf(summarize([row("twitch_clips", 590), row("twitch_clips", 599)] * 500), 30))


def test_weekly_report_fits_a_phone():
    warnings = ["Instagram cookie expires in 3 days", "SD card 91% full"]
    fits(weekly_report(ROWS, ROWS[:30], 0, 7 * 86400, warnings))


def test_status_fits_a_phone():
    until = calendar.timegm((2026, 11, 25, 14, 5, 0))
    snap = StatusSnapshot(queued=3, running=1, own_jobs=[("ABC123", "downloading"), ("XYZ789", "queued")],
                          ig=IgStatus("budget", until, 40), uptime_s=90_000,
                          versions={"yt-dlp": "2026.12.11", "gallery-dl": "1.30.10", "streamlink": "7.1.2"})
    fits(format_status(snap, is_admin=True))


def test_update_reply_fits_a_phone_even_with_long_commit_messages():
    long = ("Fourth personality: Alien Pochi 👽, superior and formal, with a sprinkle of letter-swap alien glyphs "
            "(all 50 pools written by Claude); alien /start")
    text = update_reply(UpdateResult(True, commits=[long, "Fix typo"], tools_updated=True))
    fits(text)
    assert "• Fourth personality: Alien" in text and "• Fix typo" in text


def test_weekly_report_has_the_average_for_all_links():
    assert "⏱️ Avg 20 s per link" in weekly_report([row("x", 10), row("x", 30)], [], 0, 7 * 86400, [])
