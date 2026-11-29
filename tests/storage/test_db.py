import pytest

from vid_down.storage.db import Database, SiteState

pytestmark = pytest.mark.anyio


@pytest.fixture
async def db(tmp_path):
    d = await Database.open(tmp_path / "sub" / "t.db")
    yield d
    await d.close()


async def test_wal(db):
    row = await db.fetchone("PRAGMA journal_mode")
    assert row[0] == "wal"


async def test_cache_roundtrip(db):
    assert await db.cache_get("k") is None
    await db.cache_put("k", [{"kind": "video", "file_id": "F"}], "cap", now=1.0)
    assert await db.cache_get("k") == ([{"kind": "video", "file_id": "F"}], "cap")


async def test_site_state_defaults_and_survives_reopen(tmp_path):
    path = tmp_path / "s.db"
    d = await Database.open(path)
    assert await d.site_state_get("instagram") == SiteState("instagram")
    st = SiteState("instagram", next_ok_at=5, cooldown_until=99, strikes=2, last_strike_at=7,
                   needs_cookies=True, last_request_at=3)
    await d.site_state_put(st)
    await d.close()
    d2 = await Database.open(path)
    assert await d2.site_state_get("instagram") == st
    await d2.close()


async def test_budget(db):
    for t in (30, 10, 20):
        await db.budget_add("instagram", t)
    assert await db.budget_since("instagram", 15) == [20, 30]
    await db.budget_prune("instagram", 25)
    assert await db.budget_since("instagram", 0) == [30]


async def test_stats(db):
    await db.stats_record(1, "youtube", True)
    await db.stats_record(1, "youtube", True)
    await db.stats_record(1, "youtube", False)
    assert await db.stats_for(1) == {"youtube": (2, 1)}


async def test_errors_prune(db):
    await db.error_record("J1", "fetch", "NotFound", "m", "tail", now=10)
    await db.error_record("J2", "fetch", "NotFound", "m", "tail", now=100)
    await db.errors_prune(before=50)
    rows = await db.fetchall("SELECT job_id FROM errors")
    assert [r["job_id"] for r in rows] == ["J2"]


async def test_user_seen_and_delivered(db):
    await db.user_seen(7, now=100.0)
    await db.user_seen(7, now=200.0, request=True)
    await db.user_seen(7, now=300.0, request=True)
    await db.user_delivered(7, videos=2, images=1, others=0, nbytes=1_500_000)
    await db.user_delivered(7, videos=1, images=0, others=1, nbytes=500_000)
    p = await db.user_profile(7)
    assert (p["first_seen"], p["last_seen"], p["requests"]) == (100.0, 300.0, 2)
    assert (p["downloads"], p["videos"], p["images"], p["others"], p["bytes"]) == (2, 3, 1, 1, 2_000_000)
    assert await db.user_profile(8) is None
