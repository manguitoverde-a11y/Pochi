"""Pochi's own performance numbers: per-job timing records -> per-site averages, new sites, broken sites."""
import pytest

from pochi.core.metrics import StageTimer, format_perf, looks_broken, new_sites, summarize
from pochi.storage.db import Database


class Tick:
    def __init__(self):
        self.t = 0.0

    def __call__(self):
        return self.t


def test_stage_timer_groups_steps():
    tick = Tick()
    t = StageTimer(clock=tick)
    t.enter("checking"); tick.t = 1
    t.enter("downloading"); tick.t = 11
    t.enter("processing"); tick.t = 13
    t.enter("compressing"); tick.t = 43
    t.enter("sending_photo"); tick.t = 46
    t.stop()
    assert t.totals() == {"download_s": 10, "process_s": 32, "upload_s": 3}
    assert t.compressed


def row(site, total, ok=True, **kw):
    base = dict(site=site, kind="link", ok=int(ok), total_s=total, download_s=total / 2, process_s=0,
                upload_s=1, bytes_in=10_000_000, bytes_out=8_000_000, compressed=0, cache_hit=0, files=1,
                error=None, domain=None, finished_at=0)
    base.update(kw)
    return base


def test_summary_per_site_sorted_by_use():
    s = summarize([row("x", 10), row("x", 14), row("x", 30, ok=False, error="link or site not supported"),
                   row("facebook", 41), row("instagram", 5, cache_hit=1)])
    assert [r.site for r in s] == ["x", "facebook", "instagram"]
    x = s[0]
    assert (x.jobs, x.ok) == (3, 2) and x.avg_s == 12 and x.slowest_s == 14   # time counts only jobs that worked
    assert s[2].cache_hits == 1


def test_perf_text_is_readable():
    text = format_perf(summarize([row("x", 12), row("facebook", 41)]), days=7)
    assert text.startswith("📈 Last 7 days · 2 downloads") and "𝕏 X · 1 · 100% ✅" in text
    assert "📘 Facebook · 1 · 100% ✅" in text


def test_perf_groups_sites_by_how_they_are_doing():
    rows = ([row("instagram", 30)] * 9 + [row("instagram", 30, ok=False)]
            + [row("reddit", 10)] * 2 + [row("reddit", 10, ok=False)] * 2
            + [row("local", 60)] * 3 + [row("torrent", 6180)])
    text = format_perf(summarize(rows), days=30)
    top, _, bad = text.partition("🚨 Needs a look")
    assert "🏆 Most used" in top and "📸 Instagram · 10 · 90% ✅" in top and "✂️ Edits · 3 · 100% ✅" in top
    assert "🟧 Reddit · 4 · 50% ❌" in bad
    assert "🐢 Slowest: Torrents 1 h 43 min" in text


def test_a_site_with_few_tries_is_not_called_out():
    text = format_perf(summarize([row("x", 5)] * 5 + [row("tiktok", 5, ok=False)]), days=7)
    assert "🚨" not in text and "🎵 TikTok · 1 · 0% ❌" in text


def test_busiest_day_and_hour_come_from_when_jobs_finished():
    import datetime as dt
    base = dt.datetime(2026, 12, 20, 21, 0).timestamp()
    rows = [row("x", 5, finished_at=base + i * 60) for i in range(5)] + [row("x", 5, finished_at=base + 86400)]
    text = format_perf(summarize(rows), days=7, rows=rows)
    assert "📅 Busiest: 5 in a day · 5 in an hour" in text


def test_other_sites_get_plain_names_never_links():
    rows = [row("generic", 5, domain="es.pinterest.com"), row("generic", 5, domain="bunkr.cr"),
            row("generic", 5, ok=False, domain="hdthot.com"), row("generic", 5, ok=False, domain="www.njav.com")]
    text = format_perf(summarize(rows), days=7, sites=new_sites(rows))
    assert "🛸 Other sites she tried" in text and "✅ Bunkr, Pinterest" in text and "❌ Hdthot, Njav" in text
    assert ".com" not in text and "http" not in text


def test_one_sites_detail():
    from pochi.core.metrics import format_site_perf, site_key
    import datetime as dt
    base = dt.datetime(2026, 12, 20, 21, 0).timestamp()
    rows = ([row("reddit", 11, finished_at=base)] * 2
            + [row("reddit", 18, ok=False, error="Reddit is cooling down", finished_at=base + 60)] * 2
            + [row("x", 3)])
    assert site_key("Reddit") == "reddit" and site_key("insta") == "instagram" and site_key("edits") == "local"
    assert site_key("nope") is None
    text = format_site_perf("reddit", rows, days=30)
    assert text.startswith("🟧 Reddit · last 30 days")
    assert "📊 4 tries · 2 worked (50%) ❌" in text and "📅 Busiest: 4 in a day · 4 in an hour" in text
    assert "💬 Last problem: Reddit is cooling down" in text


def test_new_sites_are_listed_by_domain():
    rows = [row("generic", 5, domain="vimeo.com"), row("generic", 6, domain="vimeo.com"),
            row("generic", 9, ok=False, domain="example.tv"), row("x", 3)]
    assert new_sites(rows) == [("vimeo.com", 2, 2), ("example.tv", 1, 0)]


def test_a_site_looks_broken_after_three_failures_in_a_row():
    assert looks_broken([row("x", 1, ok=False)] * 3)
    assert not looks_broken([row("x", 1, ok=False)] * 2)
    assert not looks_broken([row("x", 1, ok=False), row("x", 1), row("x", 1, ok=False)])


@pytest.fixture
async def db(tmp_path):
    d = await Database.open(tmp_path / "m.db")
    yield d
    await d.close()


@pytest.mark.anyio
async def test_records_are_stored_listed_and_pruned(db):
    await db.metric_add(row("x", 10, finished_at=100))
    await db.metric_add(row("x", 20, finished_at=200, ok=False))
    await db.metric_add(row("facebook", 30, finished_at=300))
    assert len(await db.metrics_since(150)) == 2
    assert [r["total_s"] for r in await db.metrics_recent("x", 5)] == [20, 10]      # newest first
    await db.metrics_prune(250)
    assert [r["site"] for r in await db.metrics_since(0)] == ["facebook"]


# --- the "site failed" alert says which site, why, and what to do ------------------------------------

def bad(site, domain, error):
    return {"site": site, "domain": domain, "error": error, "ok": 0}


def test_a_known_site_alert_names_it_with_the_reason_and_the_fix():
    from pochi.core.metrics import broken_alert
    rows = [bad("instagram", "instagram.com", "login needed")] * 3
    text = broken_alert("instagram", rows)
    assert text.startswith("⚠️ Instagram failed 3 times in a row")
    assert "login needed" in text and "/update" in text and "/cookies" in text


def test_unknown_sites_only_alert_when_its_the_same_site_and_say_so():
    from pochi.core.metrics import broken_alert
    mixed = [bad("generic", "apps.apple.com", "link or site not supported"),
             bad("generic", "example.org", "not found"), bad("generic", "foo.net", "timed out")]
    assert broken_alert("generic", mixed) is None                    # three different sites: nothing broke
    same = [bad("generic", "apps.apple.com", "link or site not supported")] * 3
    text = broken_alert("generic", same)
    assert "apps.apple.com" in text and "link or site not supported" in text
    assert "no special support" in text and "That site" not in text


def test_torrent_alerts_point_at_seedr():
    from pochi.core.metrics import broken_alert
    text = broken_alert("torrent", [bad("torrent", "seedr.cc", "timed out")] * 3)
    assert "Torrents" in text and "/seedr" in text
