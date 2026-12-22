"""SQLite-backed FIFO job queue with skip-ahead for jobs that must wait."""
from __future__ import annotations

from dataclasses import dataclass, field

import asyncio
import json
import time
from typing import Awaitable, Callable

from ..storage.db import Database
from .models import Job, lane_of


def _row_to_job(r) -> Job:
    return Job(id=r["id"], user_id=r["user_id"], chat_id=r["chat_id"], message_id=r["message_id"],
               kind=r["kind"], payload=json.loads(r["payload"]), site=r["site"], status=r["status"],
               attempts=r["attempts"], status_message_id=r["status_message_id"], created_at=r["created_at"])


MAX_INTERRUPTIONS = 2


@dataclass
class Recovery:
    resumed: list = field(default_factory=list)   # back in line, starting over
    failed: list = field(default_factory=list)    # interrupted twice: given up


class JobQueue:
    def __init__(self, db: Database, clock: Callable[[], float] = time.time):
        self.db = db
        self.clock = clock
        self.wakeup = asyncio.Event()
        self.paused = False   # /update is waiting for the running download: start nothing new
        self.hold_slow = False   # /update is waiting for a long burn/torrent: start no new slow ones

    async def waiting(self) -> list[Job]:
        """Jobs in line (not started), oldest first."""
        rows = await self.db.fetchall("SELECT * FROM jobs WHERE status='queued' ORDER BY seq")
        return [_row_to_job(r) for r in rows]

    async def enqueue(self, job: Job) -> int:
        now = self.clock()
        job.created_at = job.created_at or now

        def _ins(c):
            seq = c.execute("SELECT COALESCE(MAX(seq), 0) + 1 FROM jobs").fetchone()[0]
            c.execute("INSERT INTO jobs(id, seq, user_id, chat_id, message_id, kind, payload, site, status, "
                      "attempts, status_message_id, created_at, updated_at) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
                      (job.id, seq, job.user_id, job.chat_id, job.message_id, job.kind, json.dumps(job.payload),
                       job.site, "queued", 0, job.status_message_id, job.created_at, now))
        await self.db.transaction(_ins)
        self.wakeup.set()
        return await self.position(job.id) or 1

    async def position(self, job_id: str) -> int | None:
        row = await self.db.fetchone("SELECT seq FROM jobs WHERE id=? AND status IN ('queued','running')", (job_id,))
        if not row:
            return None
        r = await self.db.fetchone("SELECT COUNT(*) FROM jobs WHERE status IN ('queued','running') AND "
                                   "(status='running' OR seq<=?)", (row["seq"],))
        return r[0]

    async def claim_next(self, is_ready: Callable[[Job], Awaitable[bool]]) -> Job | None:
        if self.paused:
            return None
        rows = await self.db.fetchall("SELECT * FROM jobs WHERE status='queued' ORDER BY seq")
        for r in rows:
            job = _row_to_job(r)
            if self.hold_slow and lane_of(job) == "torrent":
                continue
            if not await is_ready(job):
                continue
            n = await self.db.execute(
                "UPDATE jobs SET status='running', attempts=attempts+1, updated_at=? WHERE id=? AND status='queued'",
                (self.clock(), job.id))
            if n:
                job.status, job.attempts = "running", job.attempts + 1
                return job
        return None

    async def finish(self, job_id: str, ok: bool, error: str | None = None) -> None:
        # Finished jobs are deleted: the bot keeps no record of which links anyone sent.
        await self.db.execute("DELETE FROM jobs WHERE id=?", (job_id,))

    async def set_status_message(self, job_id: str, message_id: int) -> None:
        await self.db.execute("UPDATE jobs SET status_message_id=? WHERE id=?", (message_id, job_id))

    async def recover(self) -> "Recovery":
        """After a restart or power cut: jobs that were running go back in line to start over, unless
        this is their second interruption (then they fail, so a link that crashes the bot can't loop)."""
        rows = await self.db.fetchall("SELECT * FROM jobs WHERE status='running'")
        out = Recovery()
        for r in rows:
            job = _row_to_job(r)
            times = (r["interruptions"] or 0) + 1
            if times >= MAX_INTERRUPTIONS:
                await self.finish(job.id, ok=False, error="interrupted twice")
                job.status = "failed"
                out.failed.append(job)
            else:
                await self.db.execute("UPDATE jobs SET status='queued', interruptions=? WHERE id=?", (times, job.id))
                job.status = "queued"
                out.resumed.append(job)
        return out

    async def pending_for_message(self, chat_id: int, message_id: int, exclude: str) -> int:
        """Other queued/running jobs that came from the same Telegram message (several links in one)."""
        row = await self.db.fetchone("SELECT COUNT(*) FROM jobs WHERE chat_id=? AND message_id=? AND id!=? "
                                     "AND status IN ('queued','running')", (chat_id, message_id, exclude))
        return row[0]

    async def requeue(self, job_id: str) -> None:
        """Back in line, keeping its place (Instagram asked for a rest mid-download)."""
        await self.db.execute("UPDATE jobs SET status='queued', updated_at=? WHERE id=?", (self.clock(), job_id))
        self.wakeup.set()

    async def queued_for_site(self, site: str) -> list[Job]:
        rows = await self.db.fetchall("SELECT * FROM jobs WHERE site=? AND status='queued' ORDER BY seq", (site,))
        return [_row_to_job(r) for r in rows]

    async def is_queued(self, job_id: str) -> bool:
        row = await self.db.fetchone("SELECT status FROM jobs WHERE id=?", (job_id,))
        return bool(row) and row["status"] == "queued"

    async def waiting_jobs_for(self, user_id: int, site: str) -> list[Job]:
        """This person's jobs for a site that haven't finished (waiting or running)."""
        rows = await self.db.fetchall("SELECT * FROM jobs WHERE user_id=? AND site=? AND status IN ('queued','running') "
                                      "ORDER BY seq", (user_id, site))
        return [_row_to_job(r) for r in rows]

    async def waiting_for_site(self, site: str) -> int:
        row = await self.db.fetchone("SELECT COUNT(*) n FROM jobs WHERE site=? AND status IN ('queued','running')",
                                     (site,))
        return row["n"] if row else 0

    async def running_slow(self) -> int:
        """How many slow-line jobs (torrents, subtitle burns) are running right now."""
        rows = await self.db.fetchall("SELECT * FROM jobs WHERE status='running'")
        return sum(lane_of(_row_to_job(r)) == "torrent" for r in rows)

    async def counts(self) -> tuple[int, int]:
        rows = await self.db.fetchall("SELECT status, COUNT(*) n FROM jobs WHERE status IN ('queued','running') "
                                      "GROUP BY status")
        d = {r["status"]: r["n"] for r in rows}
        return d.get("queued", 0), d.get("running", 0)

    async def jobs_for_user(self, user_id: int) -> list[Job]:
        rows = await self.db.fetchall("SELECT * FROM jobs WHERE user_id=? AND status IN ('queued','running') "
                                      "ORDER BY seq", (user_id,))
        return [_row_to_job(r) for r in rows]
