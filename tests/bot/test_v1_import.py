"""The boss sends a v1 stats.json to the bot; those numbers are added under that person's /info."""
import json
import time

import pytest

from vid_down.bot.v1_import import V1ImportError, parse_v1_stats
from vid_down.storage.db import Database

SAMPLE = {
    "user_id": 123456789, "first_name": "Sam", "last_name": None, "username": None,
    "request_count": 1200, "total_downloaded_mb": 12345.67,
    "first_seen": "2026-02-03T10:20:30.5", "last_interaction": "2026-10-01T08:00:00",
    "downloads_done": 1000, "storage_used_mb": 0, "videos_downloaded": 900, "images_downloaded": 40,
    "user_type": "basic", "status": "good",
    "services": {"chan": 100, "chaturbate": 0, "erome": 3, "facebook": 50, "instagram": 500, "mfc": 0,
                 "reddit": 60, "soop": 0, "tiktok": 20, "twitch": 0, "twitter": 200, "universal": 7,
                 "youtube": 30},
}


def raw(obj):
    return json.dumps(obj).encode()


def test_reads_a_v1_file():
    [s] = parse_v1_stats(raw(SAMPLE))
    assert s.user_id == 123456789 and s.name == "Sam"
    assert (s.requests, s.downloads, s.videos, s.images) == (1200, 1000, 900, 40)
    assert s.bytes == 12_345_670_000
    assert s.first_seen == time.mktime(time.strptime("2026-02-03 10:20:30", "%Y-%m-%d %H:%M:%S"))
    # v1 names mapped to v2's, zero counts dropped
    assert s.services == {"chan": 100, "erome": 3, "facebook": 50, "instagram": 500, "reddit": 60,
                          "tiktok": 20, "x": 200, "generic": 7, "youtube": 30}


def test_a_list_of_people_works_too():
    other = {**SAMPLE, "user_id": 5, "first_name": "Ana", "last_name": "López"}
    assert [s.name for s in parse_v1_stats(raw([SAMPLE, other]))] == ["Sam", "Ana López"]


@pytest.mark.parametrize("data,why", [(b"not json", "JSON"), (raw({"hello": 1}), "user_id"),
                                      (raw([]), "user_id"), (raw({**SAMPLE, "downloads_done": "lots"}), "downloads_done")])
def test_bad_files_explain_themselves(data, why):
    with pytest.raises(V1ImportError) as e:
        parse_v1_stats(data)
    assert why in e.value.message


@pytest.fixture
async def db(tmp_path):
    d = await Database.open(tmp_path / "s.db")
    yield d
    await d.close()


@pytest.mark.anyio
async def test_v1_numbers_add_to_v2_and_reimporting_replaces_them(db):
    [s] = parse_v1_stats(raw(SAMPLE))
    uid = s.user_id
    await db.user_seen(uid, s.last_seen + 100)                 # Sam already used v2...
    await db.user_delivered(uid, videos=1, images=0, others=0, nbytes=10_000_000)
    await db.stats_record(uid, "instagram", True)
    await db.v1_import(s)
    await db.v1_import(s)                                      # sent twice by mistake: no double counting
    p = await db.user_profile(uid)
    assert (p["downloads"], p["videos"], p["images"]) == (1001, 901, 40)
    assert p["bytes"] == 12_355_670_000
    assert p["first_seen"] == s.first_seen and p["last_seen"] == s.last_seen + 100
    assert p["name"] == "Sam"
    stats = await db.stats_for(uid)
    assert stats["instagram"] == (501, 0) and stats["x"] == (200, 0)


@pytest.mark.anyio
async def test_import_for_someone_who_never_used_v2(db):
    [s] = parse_v1_stats(raw(SAMPLE))
    await db.v1_import(s)
    p = await db.user_profile(s.user_id)
    assert p["downloads"] == 1000 and p["first_seen"] == s.first_seen and p["last_seen"] == s.last_seen


from vid_down.bot.v1_import import import_summary  # noqa: E402


def test_summary_tells_the_boss_what_happened():
    [s] = parse_v1_stats(raw(SAMPLE))
    text = import_summary([s], allowed=lambda uid: True)
    assert "Sam" in text and "1,000 downloads" in text and "12.35 GB" in text and "/info" in text
    assert "/adduser" not in text


def test_summary_warns_when_the_person_cant_use_the_bot_yet():
    [s] = parse_v1_stats(raw(SAMPLE))
    assert "/adduser 123456789" in import_summary([s], allowed=lambda uid: False)
