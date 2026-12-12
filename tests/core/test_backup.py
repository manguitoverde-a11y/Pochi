"""Backups go to the boss on Telegram; sending one back restores it (the old data is kept as a safety copy)."""
import sqlite3
import time

import pytest

from vid_down.core.backup import apply_pending_restore, backup_name, backup_summary, stage_restore, validate_backup
from vid_down.storage.db import Database

pytestmark = pytest.mark.anyio


@pytest.fixture
async def db(tmp_path):
    d = await Database.open(tmp_path / "live.db")
    yield d
    await d.close()


async def test_snapshot_is_a_full_working_copy_while_running(db, tmp_path):
    await db.execute("INSERT INTO users(user_id, downloads, name) VALUES (5, 42, 'Ana')")
    out = tmp_path / "copy.db"
    await db.backup_to(out)
    assert validate_backup(out) is None
    con = sqlite3.connect(out)
    assert con.execute("SELECT downloads FROM users WHERE user_id=5").fetchone() == (42,)
    con.close()
    assert backup_summary(out) == "1 person · 42 downloads"


def test_backup_names_carry_the_date():
    assert backup_name(time.mktime((2026, 12, 13, 20, 0, 0, 0, 0, -1))) == "pochi-backup-2026-12-13.db"


def test_wrong_files_are_refused(tmp_path):
    junk = tmp_path / "junk.db"
    junk.write_bytes(b"not a database at all")
    assert "isn't a Pochi backup" in validate_backup(junk)
    other = tmp_path / "other.db"
    con = sqlite3.connect(other); con.execute("CREATE TABLE x (a)"); con.commit(); con.close()
    assert "isn't a Pochi backup" in validate_backup(other)


async def test_restore_swaps_the_file_on_next_start_and_keeps_the_old_one(db, tmp_path):
    await db.execute("INSERT INTO users(user_id, downloads) VALUES (5, 1)")
    backup = tmp_path / "b.db"
    await db.backup_to(backup)
    await db.execute("UPDATE users SET downloads=999 WHERE user_id=5")
    await db.close()
    live = tmp_path / "live.db"
    assert apply_pending_restore(live) is None                    # nothing staged: nothing happens
    stage_restore(backup, live)
    kept = apply_pending_restore(live, now=1_000_000)
    assert kept and kept.exists() and kept.name.startswith("before-restore-")
    assert not (tmp_path / "restore-pending.db").exists()
    con = sqlite3.connect(live)
    assert con.execute("SELECT downloads FROM users WHERE user_id=5").fetchone() == (1,)
    con.close()
    con = sqlite3.connect(kept)
    assert con.execute("SELECT downloads FROM users WHERE user_id=5").fetchone() == (999,)
    con.close()


class Api:
    def __init__(self):
        self.sent = []

    async def send_one(self, chat_id, item, caption, as_document=False):
        assert item.path.exists() and validate_backup(item.path) is None
        self.sent.append((chat_id, item.path.name, item.kind, caption))


async def test_backup_goes_to_the_boss_as_a_file_with_instructions(db):
    from vid_down.core.backup import send_backup
    api = Api()
    await send_backup(db, api, 77, now=time.mktime((2026, 12, 13, 20, 0, 0, 0, 0, -1)))
    [(chat, name, kind, caption)] = api.sent
    assert chat == 77 and name == "pochi-backup-2026-12-13.db" and kind == "document"
    assert "Keep this message" in caption and "send this file back" in caption
