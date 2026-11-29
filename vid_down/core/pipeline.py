"""Runs one job end-to-end. The ONLY place errors become user messages."""
from __future__ import annotations

import asyncio
import logging
import time
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Callable, Protocol

from ..delivery.telegram import PermanentSendError, SentFile, TelegramApi, deliver, deliver_cached
from ..engines.common import DiskFull
from ..logging import job_id_var
from ..processors.convert import convert
from ..processors.probe import probe
from ..processors.telegram_ready import make_telegram_ready
from ..processors.trim import TrimSpec, trim
from ..text.captions import CONVERT, TRIM, build_caption
from .errors import SessionExpired, TimedOut, ToolFailed, UserFacingError, bug_message, display
from .models import FetchResult, Job, JobContext
from .netguard import ensure_public, system_resolve

log = logging.getLogger(__name__)


def _bytes(paths) -> int:
    total = 0
    for p in paths:
        try:
            total += Path(p).stat().st_size
        except OSError:
            pass
    return total


def _mb(paths) -> str:
    return f"{_bytes(paths) / 1e6:.1f} MB"


def _plural(n: int, word: str) -> str:
    return f"{n} {word}{'' if n == 1 else 's'}"


class StatusReporter(Protocol):
    async def stage(self, job: Job, stage: str) -> None: ...
    async def done(self, job: Job) -> None: ...
    async def failed(self, job: Job, text: str) -> None: ...


class Notifier(Protocol):
    async def admin(self, text: str) -> None: ...


@dataclass
class Deps:
    db: Any
    queue: Any
    router: Any
    runner: Any
    http: Any
    ig_guard: Any
    sessions: Any
    api: TelegramApi
    status: StatusReporter
    notifier: Notifier
    scratch: Any
    settings: Any
    clock: Callable[[], float] = time.time
    resolve: Any = None   # DNS lookup used to refuse local-network links (tests inject a fake)


class Pipeline:
    def __init__(self, deps: Deps):
        self.d = deps

    # ---- one job -------------------------------------------------------
    async def run(self, job: Job) -> None:
        token = job_id_var.set(job.id)
        started = time.monotonic()
        log.info("Job started: %s from user %s (%s)", job.kind, job.user_id, job.site)   # never the link itself
        stage = {"name": "start"}
        ok, err_text = False, None
        cancelled = False
        try:
            try:
                async with asyncio.timeout(self.d.settings.timeout_job_s):
                    try:
                        await self._attempt(job, stage, force_overflow=False)
                    except DiskFull:
                        if job.kind == "link" and job.site != "instagram":
                            log.warning("scratch full; retrying job on overflow storage")
                            await self._attempt(job, stage, force_overflow=True)
                        else:
                            raise
            except TimeoutError:
                raise TimedOut("job") from None
            except DiskFull as e:
                raise ToolFailed("disk", f"no space: {e}") from None
            ok = True
            log.info("Job done in %.0f s", time.monotonic() - started)
            await self._safe(self.d.status.done(job))
        except UserFacingError as e:
            err_text = e.user_message
            log.warning("Job failed at %s after %.0f s: %s %s", stage["name"], time.monotonic() - started,
                        type(e).__name__, e.log_detail)
            await self._record_error(job, stage["name"], e, e.log_detail)
            if isinstance(e, SessionExpired) and e.first_detection:
                await self._safe(self.d.notifier.admin(
                    f"⚠️ {display(e.site)} session expired. Send a new cookies.txt with /cookies "
                    f"(as a document)."))
            await self._safe(self.d.status.failed(job, e.user_message))
        except asyncio.CancelledError:
            cancelled = True  # shutdown: leave the job "running" so recover() requeues it once
            log.info("job interrupted by shutdown")
            raise
        except Exception as e:  # a bug
            err_text = bug_message(job.id)
            log.exception("Unexpected error at stage %s", stage["name"])
            await self._record_error(job, stage["name"], e, "")
            await self._safe(self.d.status.failed(job, err_text))
        finally:
            stop = getattr(self.d.status, "stop", None)   # end the chat action even on shutdown
            if stop is not None:
                await self._safe(stop(job))
            if not cancelled:
                await self._safe(self.d.queue.finish(job.id, ok=ok, error=err_text))
                await self._safe(self.d.db.stats_record(job.user_id, job.site, ok))
            job_id_var.reset(token)

    async def _safe(self, aw) -> None:
        try:
            await aw
        except asyncio.CancelledError:
            raise
        except Exception:
            log.exception("bookkeeping step failed")

    async def _record_error(self, job: Job, stage: str, e: BaseException, tail: str) -> None:
        await self._safe(self.d.db.error_record(job.id, stage, type(e).__name__, str(e)[:500], tail[-2000:],
                                                self.d.clock()))

    async def _attempt(self, job: Job, stage: dict, *, force_overflow: bool) -> None:
        expected = job.payload.get("file_size") if job.kind != "link" else None
        workdir = self.d.scratch.job_dir(job.id, expected_size=expected, force_overflow=force_overflow)
        try:
            async def report(name: str) -> None:
                stage["name"] = name
                await self._safe(self.d.status.stage(job, name))

            ctx = JobContext(job=job, workdir=workdir, settings=self.d.settings, runner=self.d.runner,
                             ig_guard=self.d.ig_guard, sessions=self.d.sessions, http=self.d.http, report=report)
            if job.kind == "link":
                await self._link(job, ctx, report)
            else:
                await self._media(job, ctx, report)
        finally:
            self.d.scratch.remove(workdir)

    async def _link(self, job: Job, ctx: JobContext, report) -> None:
        url = job.payload["url"]
        await ensure_public(url, self.d.resolve or system_resolve)
        source = self.d.router.route(url)
        key = source.normalize(url)
        if self.d.settings.cache_enabled:
            hit = await self.d.db.cache_get(key)
            if hit:
                files, caption = hit
                log.info("Cache hit: re-sending %s already on Telegram", _plural(len(files), "file"))
                await report("sending")
                sent_files = [SentFile(**f) for f in files]
                try:
                    await deliver_cached(self.d.api, job.chat_id, sent_files, caption)
                    await self._count(job, [f.kind for f in sent_files], 0)
                    return
                except PermanentSendError as e:
                    # File IDs only work for the bot that uploaded them (e.g. after switching tokens):
                    # forget this entry and download the link again.
                    log.warning("Cached files were rejected by Telegram (%s); downloading again", e.reason[:120])
                    await self.d.db.cache_delete(key)
        t0 = time.monotonic()
        result = await source.fetch(url, ctx.workdir, ctx)
        downloaded = _bytes(i.path for i in result.items)
        log.info("Downloaded %s (%s) with %s in %.0f s: %s", _plural(len(result.items), "file"),
                 _mb(i.path for i in result.items), source.name, time.monotonic() - t0,
                 ", ".join(i.path.name for i in result.items))
        await report("processing")
        t0 = time.monotonic()
        result.items = [await make_telegram_ready(ctx, it) for it in result.items]
        log.info("Processed in %.0f s → %s", time.monotonic() - t0, _mb(i.path for i in result.items))
        sent = await self._send(job, result, report)
        if self.d.settings.cache_enabled and sent:
            for k in [key, *result.cache_keys]:
                await self.d.db.cache_put(k, [asdict(f) for f in sent], result.caption, self.d.clock())
        await self._count(job, [i.kind for i in result.items], downloaded)

    async def _media(self, job: Job, ctx: JobContext, report) -> None:
        await report("downloading")
        src = await self.d.api.download_file(job.payload["file_id"], ctx.workdir / "input")
        log.info("Downloaded input video from Telegram (%s)", _mb([src]))
        await report("processing")
        if job.kind == "trim":
            info = await probe(ctx.runner, src, timeout=ctx.settings.timeout_probe_s)
            p = job.payload
            item = await trim(ctx, src, TrimSpec(p["start"], p["end"], p["exact"]), info.duration, info=info)
            caption = build_caption(TRIM)
        else:
            item = await convert(ctx, src)
            caption = build_caption(CONVERT)
        await self._send(job, FetchResult([item], caption, "local"), report)
        await self._count(job, [item.kind], src.stat().st_size if src.exists() else 0)

    async def _count(self, job: Job, kinds: list[str], nbytes: int) -> None:
        """Per-user totals for /info (v1's videos/images sent and total downloaded)."""
        videos = sum(k in ("video", "animation") for k in kinds)
        images = sum(k == "photo" for k in kinds)
        await self._safe(self.d.db.user_delivered(job.user_id, videos=videos, images=images,
                                                  others=len(kinds) - videos - images, nbytes=nbytes))

    async def _send(self, job: Job, result: FetchResult, report) -> list:
        await report("sending")
        log.info("Uploading %s (%s) to Telegram…", _plural(len(result.items), "file"),
                 _mb(i.path for i in result.items))
        t0 = time.monotonic()
        sent = await asyncio.wait_for(deliver(self.d.api, job.chat_id, result), self.d.settings.timeout_send_s)
        log.info("Uploaded in %.0f s", time.monotonic() - t0)
        return sent

    # ---- worker --------------------------------------------------------
    async def _is_ready(self, job: Job) -> bool:
        if job.site == "instagram":
            return await self.d.ig_guard.is_ready()
        return True

    async def worker_loop(self, stop: asyncio.Event) -> None:
        log.info("worker started")
        while not stop.is_set():
            try:
                job = await self.d.queue.claim_next(self._is_ready)
            except Exception:
                log.exception("queue error")
                job = None
            if job is not None:
                await self.run(job)
                continue
            self.d.queue.wakeup.clear()
            try:
                await asyncio.wait_for(self.d.queue.wakeup.wait(), timeout=5)
            except asyncio.TimeoutError:
                pass
        log.info("worker stopped")
