"""No links are kept: not in the database, not in the logs."""
import asyncio
import logging
import sqlite3

import pytest

from vid_down.logging import RedactingFilter, make_formatter
from vid_down.storage.db import Database, cache_key, scrub_links

URL = "https://www.reddit.com/r/WeirdThings/comments/1y2tx18/the_father_saw/"


def test_scrub_links_keeps_only_the_site():
    assert scrub_links(f"ERROR: Unsupported URL: {URL} (x)") == "ERROR: Unsupported URL: https://www.reddit.com/... (x)"
    assert scrub_links("no links here") == "no links here"


def test_cache_key_is_a_hash():
    k = cache_key(URL)
    assert len(k) == 64 and "reddit" not in k and k == cache_key(URL)


@pytest.mark.anyio
async def test_cache_stores_no_readable_link(tmp_path):
    db = await Database.open(tmp_path / "p.db")
    await db.cache_put(URL, [{"kind": "video", "file_id": "F"}], "cap", now=1)
    assert await db.cache_get(URL) == ([{"kind": "video", "file_id": "F"}], "cap")
    raw = sqlite3.connect(tmp_path / "p.db").execute("SELECT key FROM cache").fetchall()
    assert all("reddit" not in r[0] for r in raw)
    await db.close()


@pytest.mark.anyio
async def test_error_records_have_no_links(tmp_path):
    db = await Database.open(tmp_path / "e.db")
    await db.error_record("J", "download", "Unsupported", f"bad {URL}", f"tail {URL}", now=1)
    row = await db.fetchone("SELECT message, stderr_tail FROM errors")
    assert "comments" not in row["message"] and "comments" not in row["stderr_tail"]
    await db.close()


@pytest.mark.anyio
async def test_existing_database_is_cleaned_on_open(tmp_path):
    path = tmp_path / "old.db"
    db = await Database.open(path)
    await db.close()
    c = sqlite3.connect(path)
    c.execute("INSERT INTO jobs(id, seq, payload, status) VALUES ('D1', 1, ?, 'done')", (f'{{"url": "{URL}"}}',))
    c.execute("INSERT INTO jobs(id, seq, payload, status) VALUES ('F1', 2, ?, 'failed')", (f'{{"url": "{URL}"}}',))
    c.execute("INSERT INTO jobs(id, seq, payload, status) VALUES ('Q1', 3, ?, 'queued')", (f'{{"url": "{URL}"}}',))
    c.execute("INSERT INTO cache VALUES (?, '[]', 'cap', 1)", (URL,))
    c.execute("INSERT INTO errors VALUES ('J', 's', 't', ?, ?, 1)", (URL, URL))
    c.commit(); c.close()
    db = await Database.open(path)
    ids = [r["id"] for r in await db.fetchall("SELECT id FROM jobs")]
    assert ids == ["Q1"]                                     # a queued job still needs its link
    keys = [r["key"] for r in await db.fetchall("SELECT key FROM cache")]
    assert keys == [cache_key(URL)] and await db.cache_get(URL) is not None
    err = await db.fetchone("SELECT message, stderr_tail FROM errors")
    assert "comments" not in err["message"] + err["stderr_tail"]
    await db.close()


def test_logs_never_contain_full_links():
    rec = logging.LogRecord("t", logging.INFO, __file__, 1, "Job started %s", (URL,), None)
    RedactingFilter([]).filter(rec)
    out = make_formatter().format(rec)
    assert "comments" not in out and "https://www.reddit.com/..." in out


def test_cache_key_changes_with_caption_version(monkeypatch):
    from vid_down.text import privacy
    before = privacy.cache_key(URL)
    monkeypatch.setattr(privacy, "CACHE_VERSION", privacy.CACHE_VERSION + 1)
    assert privacy.cache_key(URL) != before
