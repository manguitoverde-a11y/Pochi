"""SQLite (WAL) storage. One connection, guarded by a lock, used from worker threads."""
from __future__ import annotations

import asyncio
import json
import sqlite3
import threading
from dataclasses import asdict, dataclass, fields
from pathlib import Path

from ..text.privacy import cache_key, scrub_links

__all__ = ["Database", "SiteState", "cache_key", "scrub_links"]

SCHEMA = """
CREATE TABLE IF NOT EXISTS jobs (id TEXT PRIMARY KEY, seq INTEGER NOT NULL, user_id INTEGER, chat_id INTEGER,
  message_id INTEGER, kind TEXT, payload TEXT, site TEXT, status TEXT, attempts INTEGER DEFAULT 0,
  status_message_id INTEGER, error TEXT, created_at REAL, updated_at REAL);
CREATE INDEX IF NOT EXISTS jobs_status_seq ON jobs(status, seq);
CREATE TABLE IF NOT EXISTS cache (key TEXT PRIMARY KEY, files TEXT, caption TEXT, created_at REAL);
CREATE TABLE IF NOT EXISTS site_state (site TEXT PRIMARY KEY, next_ok_at REAL, cooldown_until REAL, strikes INTEGER,
  last_strike_at REAL, needs_cookies INTEGER, last_request_at REAL);
CREATE TABLE IF NOT EXISTS site_budget (site TEXT, ts REAL);
CREATE TABLE IF NOT EXISTS stats (user_id INTEGER, site TEXT, successes INTEGER DEFAULT 0, failures INTEGER DEFAULT 0,
  PRIMARY KEY (user_id, site));
CREATE TABLE IF NOT EXISTS users (user_id INTEGER PRIMARY KEY, first_seen REAL, last_seen REAL,
  requests INTEGER DEFAULT 0, downloads INTEGER DEFAULT 0, videos INTEGER DEFAULT 0, images INTEGER DEFAULT 0,
  others INTEGER DEFAULT 0, bytes INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS allowed_users (user_id INTEGER PRIMARY KEY, name TEXT, added_by INTEGER,
  added_at REAL);
CREATE TABLE IF NOT EXISTS user_prefs (user_id INTEGER, key TEXT, value TEXT, PRIMARY KEY (user_id, key));
CREATE TABLE IF NOT EXISTS kv (key TEXT PRIMARY KEY, value TEXT);
CREATE TABLE IF NOT EXISTS cleanup (chat_id INTEGER, message_id INTEGER, due_at REAL, PRIMARY KEY (chat_id, message_id));
CREATE TABLE IF NOT EXISTS shares (token TEXT PRIMARY KEY, user_id INTEGER, files TEXT, caption TEXT,
  created_at REAL, shared INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS v1_users (user_id INTEGER PRIMARY KEY, first_seen REAL, last_seen REAL,
  requests INTEGER, downloads INTEGER, videos INTEGER, images INTEGER, bytes INTEGER, imported_at REAL);
CREATE TABLE IF NOT EXISTS v1_stats (user_id INTEGER, site TEXT, successes INTEGER, PRIMARY KEY (user_id, site));
CREATE TABLE IF NOT EXISTS job_metrics (id INTEGER PRIMARY KEY AUTOINCREMENT, finished_at REAL, site TEXT,
  kind TEXT, ok INTEGER, total_s REAL, download_s REAL, process_s REAL, upload_s REAL, bytes_in INTEGER,
  bytes_out INTEGER, compressed INTEGER, cache_hit INTEGER, files INTEGER, error TEXT, domain TEXT);
CREATE INDEX IF NOT EXISTS job_metrics_time ON job_metrics(finished_at);
CREATE TABLE IF NOT EXISTS errors (job_id TEXT, stage TEXT, type TEXT, message TEXT, stderr_tail TEXT, created_at REAL);
"""


def _add_missing_columns(conn: sqlite3.Connection) -> None:
    cols = {r[1] for r in conn.execute("PRAGMA table_info(users)")}
    if "name" not in cols:
        conn.execute("ALTER TABLE users ADD COLUMN name TEXT")
    jobs = {r[1] for r in conn.execute("PRAGMA table_info(jobs)")}
    if "interruptions" not in jobs:   # restarts/power cuts, counted apart from Instagram's rests
        conn.execute("ALTER TABLE jobs ADD COLUMN interruptions INTEGER DEFAULT 0")


def _forget_links(conn: sqlite3.Connection) -> None:
    """Clean databases from older versions: no finished jobs, no readable links anywhere."""
    conn.execute("DELETE FROM jobs WHERE status IN ('done', 'failed')")
    for (key,) in conn.execute("SELECT key FROM cache").fetchall():
        if len(key) != 64 or "/" in key:
            conn.execute("INSERT OR REPLACE INTO cache(key, files, caption, created_at) "
                         "SELECT ?, files, caption, created_at FROM cache WHERE key=?", (cache_key(key), key))
            conn.execute("DELETE FROM cache WHERE key=?", (key,))
    for rowid, msg, tail in conn.execute("SELECT rowid, message, stderr_tail FROM errors").fetchall():
        clean = (scrub_links(msg or ""), scrub_links(tail or ""))
        if clean != (msg or "", tail or ""):
            conn.execute("UPDATE errors SET message=?, stderr_tail=? WHERE rowid=?", (*clean, rowid))


@dataclass
class SiteState:
    site: str
    next_ok_at: float = 0.0
    cooldown_until: float = 0.0
    strikes: int = 0
    last_strike_at: float = 0.0
    needs_cookies: bool = False
    last_request_at: float = 0.0


class Database:
    def __init__(self, conn: sqlite3.Connection):
        self._conn = conn
        self._lock = threading.Lock()

    @classmethod
    async def open(cls, path: Path) -> "Database":
        def _open() -> sqlite3.Connection:
            Path(path).parent.mkdir(parents=True, exist_ok=True)
            conn = sqlite3.connect(str(path), check_same_thread=False, isolation_level=None)
            conn.row_factory = sqlite3.Row
            conn.execute("PRAGMA journal_mode=WAL")
            conn.execute("PRAGMA foreign_keys=ON")
            conn.execute("PRAGMA busy_timeout=5000")
            conn.executescript(SCHEMA)
            _add_missing_columns(conn)
            _forget_links(conn)
            return conn
        return cls(await asyncio.to_thread(_open))

    def _call(self, fn):
        with self._lock:
            return fn(self._conn)

    async def _run(self, fn):
        return await asyncio.to_thread(self._call, fn)

    async def execute(self, sql: str, params=()) -> int:
        return await self._run(lambda c: c.execute(sql, params).rowcount)

    async def fetchone(self, sql: str, params=()):
        return await self._run(lambda c: c.execute(sql, params).fetchone())

    async def fetchall(self, sql: str, params=()) -> list:
        return await self._run(lambda c: c.execute(sql, params).fetchall())

    async def transaction(self, fn):
        """Run fn(conn) inside BEGIN IMMEDIATE ... COMMIT, atomically."""
        def _tx(c):
            c.execute("BEGIN IMMEDIATE")
            try:
                out = fn(c)
            except BaseException:
                c.execute("ROLLBACK")
                raise
            c.execute("COMMIT")
            return out
        return await self._run(_tx)

    async def close(self) -> None:
        await self._run(lambda c: c.close())

    # cache
    async def cache_get(self, key: str):
        row = await self.fetchone("SELECT files, caption FROM cache WHERE key=?", (cache_key(key),))
        return (json.loads(row["files"]), row["caption"]) if row else None

    async def cache_put(self, key: str, files: list[dict], caption: str, now: float) -> None:
        await self.execute("INSERT OR REPLACE INTO cache(key, files, caption, created_at) VALUES (?,?,?,?)",
                           (cache_key(key), json.dumps(files), caption, now))

    async def cache_delete(self, key: str) -> None:
        await self.execute("DELETE FROM cache WHERE key=?", (cache_key(key),))

    # site state
    async def site_state_get(self, site: str) -> SiteState:
        row = await self.fetchone("SELECT * FROM site_state WHERE site=?", (site,))
        if not row:
            return SiteState(site)
        vals = {f.name: row[f.name] for f in fields(SiteState)}
        vals["needs_cookies"] = bool(vals["needs_cookies"])
        return SiteState(**vals)

    async def site_state_put(self, st: SiteState) -> None:
        d = asdict(st)
        d["needs_cookies"] = int(d["needs_cookies"])
        cols = ",".join(d)
        await self.execute(f"INSERT OR REPLACE INTO site_state({cols}) VALUES ({','.join('?' * len(d))})",
                           tuple(d.values()))

    # budget
    async def budget_add(self, site: str, ts: float) -> None:
        await self.execute("INSERT INTO site_budget(site, ts) VALUES (?,?)", (site, ts))

    async def budget_since(self, site: str, since: float) -> list[float]:
        rows = await self.fetchall("SELECT ts FROM site_budget WHERE site=? AND ts>=? ORDER BY ts", (site, since))
        return [r["ts"] for r in rows]

    async def budget_prune(self, site: str, before: float) -> None:
        await self.execute("DELETE FROM site_budget WHERE site=? AND ts<?", (site, before))

    # stats
    async def stats_record(self, user_id: int, site: str, ok: bool) -> None:
        col = "successes" if ok else "failures"
        await self.execute(
            f"INSERT INTO stats(user_id, site, {col}) VALUES (?,?,1) "
            f"ON CONFLICT(user_id, site) DO UPDATE SET {col}={col}+1", (user_id, site))

    async def stats_for(self, user_id: int) -> dict[str, tuple[int, int]]:
        """v2's counts plus any imported from the old bot."""
        rows = await self.fetchall("SELECT site, successes, failures FROM stats WHERE user_id=?", (user_id,))
        out = {r["site"]: (r["successes"], r["failures"]) for r in rows}
        for r in await self.fetchall("SELECT site, successes FROM v1_stats WHERE user_id=?", (user_id,)):
            ok, failed = out.get(r["site"], (0, 0))
            out[r["site"]] = (ok + r["successes"], failed)
        return out

    # users (/info)
    async def user_seen(self, user_id: int, now: float, request: bool = False, name: str | None = None) -> None:
        await self.execute(
            "INSERT INTO users(user_id, first_seen, last_seen, requests, name) VALUES (?,?,?,?,?) "
            "ON CONFLICT(user_id) DO UPDATE SET last_seen=excluded.last_seen, requests=requests+excluded.requests, "
            "name=COALESCE(excluded.name, name)",
            (user_id, now, now, int(request), name))

    async def user_name(self, user_id: int) -> str | None:
        row = await self.fetchone("SELECT name FROM users WHERE user_id=?", (user_id,))
        return row["name"] if row and row["name"] else None

    async def user_delivered(self, user_id: int, *, videos: int, images: int, others: int, nbytes: int) -> None:
        await self.execute(
            "INSERT INTO users(user_id, downloads, videos, images, others, bytes) VALUES (?,1,?,?,?,?) "
            "ON CONFLICT(user_id) DO UPDATE SET downloads=downloads+1, videos=videos+excluded.videos, "
            "images=images+excluded.images, others=others+excluded.others, bytes=bytes+excluded.bytes",
            (user_id, videos, images, others, nbytes))

    async def user_profile(self, user_id: int) -> dict | None:
        """v2's numbers plus any imported from the old bot (earliest first-seen, latest last-seen)."""
        row = await self.fetchone("SELECT * FROM users WHERE user_id=?", (user_id,))
        v1 = await self.fetchone("SELECT * FROM v1_users WHERE user_id=?", (user_id,))
        if not v1:
            return dict(row) if row else None
        p = dict(row) if row else {"user_id": user_id, "name": None}
        for k in ("requests", "downloads", "videos", "images", "bytes"):
            p[k] = (p.get(k) or 0) + (v1[k] or 0)
        firsts = [t for t in (p.get("first_seen"), v1["first_seen"]) if t]
        lasts = [t for t in (p.get("last_seen"), v1["last_seen"]) if t]
        p["first_seen"] = min(firsts) if firsts else None
        p["last_seen"] = max(lasts) if lasts else None
        return p

    async def v1_import(self, s) -> None:
        """Store one person's old-bot stats (bot.v1_import.V1Stats). Importing again replaces, never adds."""
        def work(conn):
            conn.execute("INSERT OR REPLACE INTO v1_users VALUES (?,?,?,?,?,?,?,?,strftime('%s','now'))",
                         (s.user_id, s.first_seen, s.last_seen, s.requests, s.downloads, s.videos, s.images,
                          s.bytes))
            conn.execute("DELETE FROM v1_stats WHERE user_id=?", (s.user_id,))
            conn.executemany("INSERT INTO v1_stats VALUES (?,?,?)",
                             [(s.user_id, site, n) for site, n in s.services.items()])
            conn.execute("INSERT INTO users(user_id, name) VALUES (?,?) "
                         "ON CONFLICT(user_id) DO UPDATE SET name=COALESCE(name, excluded.name)", (s.user_id, s.name))
        await self.transaction(work)

    # allowed users (added by the admin from Telegram)
    async def allowed_add(self, user_id: int, name: str, added_by: int, now: float) -> None:
        await self.execute("INSERT OR REPLACE INTO allowed_users VALUES (?,?,?,?)", (user_id, name, added_by, now))

    async def allowed_remove(self, user_id: int) -> bool:
        return await self.execute("DELETE FROM allowed_users WHERE user_id=?", (user_id,)) > 0

    async def allowed_list(self) -> list[dict]:
        rows = await self.fetchall("SELECT user_id, name, added_at FROM allowed_users ORDER BY added_at")
        return [dict(r) for r in rows]

    # per-user settings and bot-wide values
    async def pref_get(self, user_id: int, key: str) -> str | None:
        row = await self.fetchone("SELECT value FROM user_prefs WHERE user_id=? AND key=?", (user_id, key))
        return row["value"] if row else None

    async def pref_set(self, user_id: int, key: str, value: str) -> None:
        await self.execute("INSERT OR REPLACE INTO user_prefs VALUES (?,?,?)", (user_id, key, value))

    # ---- performance records (core/metrics.py): no links, no user IDs -------------------------------
    METRIC_FIELDS = ("finished_at", "site", "kind", "ok", "total_s", "download_s", "process_s", "upload_s",
                     "bytes_in", "bytes_out", "compressed", "cache_hit", "files", "error", "domain")

    async def metric_add(self, m: dict) -> None:
        cols = self.METRIC_FIELDS
        await self.execute(f"INSERT INTO job_metrics({','.join(cols)}) VALUES ({','.join('?' * len(cols))})",
                           tuple(m.get(c) for c in cols))

    async def metrics_since(self, t: float) -> list:
        return await self.fetchall("SELECT * FROM job_metrics WHERE finished_at>=? ORDER BY finished_at", (t,))

    async def metrics_recent(self, site: str, n: int) -> list:
        return await self.fetchall("SELECT * FROM job_metrics WHERE site=? ORDER BY finished_at DESC, id DESC LIMIT ?",
                                   (site, n))

    async def total_downloads(self) -> int:
        """Everything Pochi ever delivered, old-bot numbers included."""
        a = await self.fetchone("SELECT COALESCE(SUM(downloads), 0) n FROM users")
        b = await self.fetchone("SELECT COALESCE(SUM(downloads), 0) n FROM v1_users")
        return int(a["n"]) + int(b["n"])

    async def metrics_prune(self, before: float) -> None:
        await self.execute("DELETE FROM job_metrics WHERE finished_at<?", (before,))

    async def kv_prefix(self, prefix: str) -> dict[str, str]:
        rows = await self.fetchall("SELECT key, value FROM kv WHERE key LIKE ?", (prefix + "%",))
        return {r["key"]: r["value"] for r in rows}

    async def backup_to(self, path) -> None:
        """A consistent copy of the whole database, safe while Pochi keeps working."""
        def work():
            with self._lock:
                dest = sqlite3.connect(str(path))
                try:
                    self._conn.backup(dest)
                finally:
                    dest.close()
        await asyncio.to_thread(work)

    async def kv_get(self, key: str) -> str | None:
        row = await self.fetchone("SELECT value FROM kv WHERE key=?", (key,))
        return row["value"] if row else None

    async def kv_set(self, key: str, value: str | None) -> None:
        if value is None:
            await self.execute("DELETE FROM kv WHERE key=?", (key,))
        else:
            await self.execute("INSERT OR REPLACE INTO kv VALUES (?,?)", (key, value))

    # messages to delete later (commands, their replies, failed downloads, update notices)
    async def cleanup_add(self, chat_id: int, message_ids: list[int], due_at: float) -> None:
        for mid in message_ids:
            await self.execute("INSERT OR REPLACE INTO cleanup VALUES (?,?,?)", (chat_id, mid, due_at))

    async def cleanup_bump(self, chat_id: int, message_id: int, due_at: float) -> None:
        await self.execute("UPDATE cleanup SET due_at=? WHERE chat_id=? AND message_id=?", (due_at, chat_id, message_id))

    async def cleanup_due(self, now: float) -> list[tuple[int, int]]:
        rows = await self.fetchall("SELECT chat_id, message_id FROM cleanup WHERE due_at<=?", (now,))
        return [(r["chat_id"], r["message_id"]) for r in rows]

    async def cleanup_remove(self, chat_id: int, message_id: int) -> None:
        await self.execute("DELETE FROM cleanup WHERE chat_id=? AND message_id=?", (chat_id, message_id))

    # share-to-channel offers (Telegram file IDs only, never links)
    async def share_put(self, token: str, user_id: int, files: list[dict], caption: str, now: float) -> None:
        await self.execute("INSERT INTO shares(token, user_id, files, caption, created_at) VALUES (?,?,?,?,?)",
                           (token, user_id, json.dumps(files), caption, now))

    async def share_get(self, token: str) -> dict | None:
        row = await self.fetchone("SELECT * FROM shares WHERE token=?", (token,))
        if not row:
            return None
        d = dict(row)
        d["files"] = json.loads(d["files"])
        return d

    async def share_mark(self, token: str) -> bool:
        return await self.execute("UPDATE shares SET shared=1 WHERE token=? AND shared=0", (token,)) > 0

    async def shares_prune(self, before: float) -> None:
        await self.execute("DELETE FROM shares WHERE created_at<?", (before,))

    # errors
    async def error_record(self, job_id: str, stage: str, type_: str, message: str, stderr_tail: str,
                           now: float) -> None:
        await self.execute("INSERT INTO errors VALUES (?,?,?,?,?,?)",
                           (job_id, stage, type_, scrub_links(message), scrub_links(stderr_tail), now))

    async def errors_prune(self, before: float) -> None:
        await self.execute("DELETE FROM errors WHERE created_at<?", (before,))
