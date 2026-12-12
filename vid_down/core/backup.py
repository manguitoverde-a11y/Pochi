"""Backups of Pochi's database (stats, settings, added people, Instagram counters).

They go to the boss on Telegram - off the SD card, free, and on their phone. Sending one back restores it:
the file is staged next to the live database and swapped in on the next start, and the data it replaces
is kept as before-restore-<time>.db. Cookies are never in a backup (they're separate files, and logins)."""
from __future__ import annotations

import shutil
import sqlite3
import time
from pathlib import Path

NEEDED = {"jobs", "users", "kv", "cache"}   # tables every Pochi database has
PENDING = "restore-pending.db"


def backup_name(now: float) -> str:
    return time.strftime("pochi-backup-%Y-%m-%d.db", time.localtime(now))


def validate_backup(path: Path) -> str | None:
    """None if it's a healthy Pochi database, otherwise why not (plain words)."""
    try:
        con = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
        try:
            tables = {r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table'")}
            ok = con.execute("PRAGMA integrity_check").fetchone()[0]
        finally:
            con.close()
    except sqlite3.Error:
        return "That file isn't a Pochi backup (it's not a database)."
    if not NEEDED <= tables:
        return "That file isn't a Pochi backup (it's some other database)."
    if ok != "ok":
        return "That backup is damaged, so I didn't use it."
    return None


def backup_summary(path: Path) -> str:
    con = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    try:
        people = con.execute("SELECT COUNT(*) FROM users").fetchone()[0]
        total = con.execute("SELECT COALESCE(SUM(downloads), 0) FROM users").fetchone()[0]
        try:
            total += con.execute("SELECT COALESCE(SUM(downloads), 0) FROM v1_users").fetchone()[0]
        except sqlite3.Error:
            pass
    finally:
        con.close()
    return f"{people} {'person' if people == 1 else 'people'} · {total:,} downloads"


def stage_restore(backup: Path, live_db: Path) -> Path:
    """Put the backup next to the live database; it's swapped in when Pochi next starts."""
    target = live_db.with_name(PENDING)
    shutil.copyfile(backup, target)
    return target


def apply_pending_restore(live_db: Path, now: float | None = None) -> Path | None:
    """At startup, before the database opens: swap in a staged backup. Returns where the old data was kept."""
    pending = live_db.with_name(PENDING)
    if not pending.exists():
        return None
    stamp = time.strftime("%Y%m%d-%H%M%S", time.localtime(now if now is not None else time.time()))
    kept = live_db.with_name(f"before-restore-{stamp}.db")
    if live_db.exists():
        con = sqlite3.connect(live_db)   # fold the write-ahead log in, so the kept copy is complete
        try:
            con.execute("PRAGMA wal_checkpoint(TRUNCATE)")
        finally:
            con.close()
        live_db.replace(kept)
    for extra in ("-wal", "-shm"):
        side = live_db.with_name(live_db.name + extra)
        if side.exists():
            side.unlink()
    pending.replace(live_db)
    return kept if kept.exists() else None


async def send_backup(db, api, chat_id: int, now: float | None = None) -> None:
    """Snapshot the database and send it to the boss as a file (the temp copy is removed afterwards)."""
    import tempfile
    from .models import MediaItem
    now = time.time() if now is None else now
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / backup_name(now)
        await db.backup_to(path)
        day = time.localtime(now)
        caption = (f"🗄️ Pochi backup · {time.strftime('%b', day)} {day.tm_mday}\n{backup_summary(path)}\n\n"
                   "Keep this message! To restore, send this file back to me.")
        await api.send_one(chat_id, MediaItem(path, "document"), caption, as_document=True)
