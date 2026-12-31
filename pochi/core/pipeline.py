"""Runs one job end-to-end. The ONLY place errors become user messages."""
from __future__ import annotations

import asyncio
import html
import dataclasses
from collections import Counter
import contextlib
import logging
import time
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Callable, Protocol

from ..delivery.telegram import (PermanentSendError, SentFile, TelegramApi, deliver, deliver_cached, spoiler_var,
                                 send_timeout, whatsapp_rows)
from ..engines.common import DiskFull
from ..logging import job_id_var, user_var
from ..delivery.naming import pochi_names
from ..engines.live_ytdlp import record_from_page, record_live_ytdlp
from ..engines.streamlink import is_cam_site, is_live_channel, live_caption, record_live
from ..bot.buttons import BRIEF_S, brief, pack, stay
from ..bot.status import sending_stage
from ..bot.sharing import SHOW_S as SHARE_S
from ..processors.audio_only import extract_audio
from ..text import messages as M
from ..text.captions import host_of
from ..processors.convert import convert
from ..processors.probe import probe
from ..processors.split import split_parts
from ..processors.details import add_details
from ..processors.subtitles import as_file, burn, is_subtitle, language_of
from ..processors.telegram_ready import make_telegram_ready
from ..processors.trim import TrimSpec, trim
from .errors import (InvalidInput, SessionExpired, SiteCoolingDown, TimedOut, ToolFailed, Unsupported,
                     UserFacingError,
                     bug_message, display)
from .livestop import LiveStops
from .models import FetchResult, Job, JobContext, MediaItem, lane_of  # noqa: F401 (lane_of re-exported)
from .netguard import ensure_public, system_resolve
from .metrics import BROKEN_AFTER, StageTimer, broken_alert
from .progress import Throttle
from .report import USER_MILESTONES, milestone_crossed
from .summary import describe_failure, session_alert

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
    prefs: Any = None     # bot.prefs.Prefs (personal settings); None = defaults
    sharing: Any = None   # bot.sharing.Sharing (Share to channel button); None = off
    blur: Any = None      # bot.blur.BlurOffers (🕵️‍♀️ per-video blur button); None = off
    findsubs: Any = None  # findsubs.FindSubs (💬 Find subtitles under torrent videos); None = off
    cleaner: Any = None   # bot.autodelete.Cleaner (saved to-do list: survives a restart)
    buttons: Any = None   # bot.buttons.Buttons (🔘 every button under a download: stays or brief)
    audio: Any = None     # bot.audio_button.AudioButton (🎧 Just the audio under YouTube videos); None = off
    reddit_line: Any = None   # guards.reddit.RedditLine (🟧 Reddit links wait out a pause, spaced); None = off


IG_MAX_TRIES = 6   # Instagram jobs put back in line at most this many times


def subs_caption(lang: str | None, base: str = "") -> str:
    """The video's own caption + 📜 EN (which subtitles it has; burned in or not, you can tell by looking)."""
    tag = f"📜 {lang.upper()}" if lang else "📜"
    return f"{base} · {tag}" if base else tag


class Pipeline:
    def __init__(self, deps: Deps):
        self.d = deps
        self.live_stops = LiveStops()   # recordings that ⏹ Stop and send / /livestop can end early
        # Three lanes (a live recording or a torrent doesn't hold up normal links), but the heavy ffmpeg step
        # (re-packing, squishing, MP3) only ever runs once at a time so the Pi isn't overloaded.
        self.heavy = asyncio.Lock()
        self.active = 0                 # jobs running right now (the AI writer waits for 0)
        self.after_job = lambda: None   # called when each job ends
        self._eta_shown: dict[str, str] = {}   # last Instagram wait message shown per job
        self._facts: dict[str, dict] = {}       # per running job: timer, cache hit, sizes (for job_metrics)

    # ---- one job -------------------------------------------------------
    async def run(self, job: Job) -> None:
        token = job_id_var.set(job.id)
        voice = M.persona_var.set(await self._persona(job))   # messages in the sender's personality
        blur = spoiler_var.set(await self._pref(job, "spoiler"))   # their spoiler setting
        started = time.monotonic()
        who = await self._who(job)
        person = user_var.set(who)   # console: this job's lines in this person's color
        what = f"{display(job.site)} link" if job.kind == "link" else f"/{job.kind}"
        log.info("==> New job: %s from %s", what, who)   # never the link itself
        stage = {"name": "start"}
        facts = self._facts[job.id] = {"timer": StageTimer(), "cache_hit": False, "bytes_in": 0, "bytes_out": 0,
                                       "files": 0, "domain": None}
        ok, err_text, failure = False, None, None
        cancelled = requeued = False
        try:
            try:
                limit = (self.d.settings.timeout_slow_job_s if lane_of(job) == "torrent"
                         else self.d.settings.timeout_job_s)   # 🏴‍☠️💬 the slow line gets hours, not minutes
                async with asyncio.timeout(limit) as deadline:
                    facts["deadline"] = deadline   # slow work (squishing, /live) pushes it back
                    try:
                        await self._attempt(job, stage, force_overflow=False)
                    except DiskFull:
                        if job.kind == "link" and job.site != "instagram":
                            log.warning("scratch full; retrying job on overflow storage")
                            await self._attempt(job, stage, force_overflow=True)
                        else:
                            raise
            except TimeoutError:
                raise TimedOut("job", minutes=(time.monotonic() - started) / 60) from None
            except DiskFull as e:
                raise ToolFailed("disk", f"no space: {e}") from None
            ok = True
            log.info("<== Done in %.0f s", time.monotonic() - started)
            await self._safe(self.d.status.done(job))
        except UserFacingError as e:
            if isinstance(e, SiteCoolingDown) and self._can_wait(job):
                requeued = True   # Instagram wants a rest: keep the link and try later
                await self._back_in_line(job, started)
            else:
                failure = describe_failure(e)
                err_text = e.user_message
                log.warning("<== Failed after %.0f s (while %s): %s", time.monotonic() - started, stage["name"],
                            describe_failure(e))
                log.debug("failure detail: %s %s", type(e).__name__, e.log_detail)
                await self._record_error(job, stage["name"], e, e.log_detail)
                if isinstance(e, SessionExpired) and e.first_detection:
                    await self._safe(self.d.notifier.admin(session_alert(e.site, await self._ig_paused())))
                if isinstance(e, SiteCoolingDown) and job.site == "reddit":   # 🟧 friends never see the pause
                    err_text = M.DOWNLOAD_FAILED
                await self._safe(self.d.status.failed(job, err_text))
        except asyncio.CancelledError:
            cancelled = True  # shutdown: leave the job "running" so recover() requeues it once
            log.info("job interrupted by shutdown")
            raise
        except Exception as e:  # a bug
            failure = "a bug"
            err_text = bug_message(job.id)
            log.exception("<== Failed after %.0f s (while %s): a bug, details below", time.monotonic() - started,
                          stage["name"])
            await self._record_error(job, stage["name"], e, "")
            await self._safe(self.d.status.failed(job, err_text))
        finally:
            stop = getattr(self.d.status, "stop", None)   # end the chat action even on shutdown
            if stop is not None:
                await self._safe(stop(job))
            facts = self._facts.pop(job.id, facts)
            if not cancelled and not requeued:
                await self._safe(self._measure(job, ok, failure, time.monotonic() - started, facts))
                await self._safe(self.d.queue.finish(job.id, ok=ok, error=err_text))
                await self._safe(self.d.db.stats_record(job.user_id, job.site, ok))
            spoiler_var.reset(blur)
            M.persona_var.reset(voice)
            user_var.reset(person)
            job_id_var.reset(token)

    async def _ig_paused(self) -> str | None:
        guard = getattr(self.d, "ig_guard", None)
        return await guard.paused() if guard is not None else None

    def _can_wait(self, job: Job) -> bool:
        if job.kind != "link":
            return False
        if job.site == "reddit" and self.d.reddit_line is not None:   # 🟧 waits out Reddit's pause
            from ..guards.reddit import MAX_TRIES
            return job.attempts < MAX_TRIES
        return job.site == "instagram" and job.attempts < IG_MAX_TRIES

    async def _tell_boss_reddit_paused(self) -> None:
        """⚠️ One note to the boss per Reddit pause (friends only ever see 'arriving around …')."""
        until = await self.d.sessions.resting("reddit")
        if not until or await self.d.db.kv_get("reddit_pause_told") == f"{until:.0f}":
            return
        await self.d.db.kv_set("reddit_pause_told", f"{until:.0f}")
        waiting = await self.d.queue.waiting_for_site("reddit")
        await self.d.notifier.admin(f"⚠️ Reddit asked for a pause until {time.strftime('%H:%M', time.localtime(until))}. "
                                    f"{waiting} Reddit link(s) wait in line; they go out one at a time after.")

    async def _wait_for(self, job: Job, ahead: int) -> float | None:
        if job.site == "reddit" and self.d.reddit_line is not None:
            return await self.d.reddit_line.wait_s(ahead=ahead)
        return await self.d.ig_guard.estimated_wait(ahead=ahead)

    async def _back_in_line(self, job: Job, started: float) -> None:
        await self.d.queue.requeue(job.id)
        pos = await self.d.queue.position(job.id) or 1
        ahead = max(0, await self.d.queue.waiting_for_site(job.site) - 1)
        wait = await self._wait_for(job, ahead)
        if job.site == "reddit":
            await self._safe(self._tell_boss_reddit_paused())
        log.info("<== %s needs a rest: back in line after %.0f s (try %d)", display(job.site),
                 time.monotonic() - started, job.attempts)
        waiting = getattr(self.d.status, "waiting", None)
        if waiting is not None:
            await self._safe(waiting(job, M.queue_message(pos, wait, self.d.clock(), site=job.site)))

    async def _who(self, job: Job) -> str:
        try:
            name = await self.d.db.user_name(job.user_id)
        except Exception:
            name = None
        return name or f"user {job.user_id}"

    async def _safe(self, aw):
        """Run a bookkeeping step; a failure is logged, never fatal (returns None then)."""
        try:
            return await aw
        except asyncio.CancelledError:
            raise
        except Exception:
            log.exception("bookkeeping step failed")

    async def _record_error(self, job: Job, stage: str, e: BaseException, tail: str) -> None:
        await self._safe(self.d.db.error_record(job.id, stage, type(e).__name__, str(e)[:500], tail[-2000:],
                                                self.d.clock()))

    async def _attempt(self, job: Job, stage: dict, *, force_overflow: bool) -> None:
        expected = job.payload.get("file_size") if job.kind != "link" else None
        slow = lane_of(job) in ("torrent", "live")   # 🏴‍☠️🔥🔴 movies, burns and 45-min lives: SD card
        workdir = self.d.scratch.job_dir(job.id, expected_size=expected, force_overflow=force_overflow or slow)
        try:
            async def report(name: str) -> None:
                stage["name"] = name
                if job.id in self._facts:
                    self._facts[job.id]["timer"].enter(name)
                if name == "compressing":
                    self._extend(job, self.d.settings.timeout_compress_extra_s)
                await self._safe(self.d.status.stage(job, name))

            throttle = Throttle()
            show_progress = getattr(self.d.status, "progress", None)

            async def progress(pct: float) -> None:
                if show_progress is not None and throttle.ready(pct):
                    await self._safe(show_progress(job, stage["name"], pct))

            ctx = JobContext(job=job, workdir=workdir, settings=self.d.settings, runner=self.d.runner,
                             ig_guard=self.d.ig_guard, sessions=self.d.sessions, http=self.d.http, report=report,
                             progress=progress, more_time=lambda s: self._extend(job, s),
                             low_priority=lane_of(job) == "torrent", keep_codecs=job.site in ("torrent", "live"),
                             allow_parts=job.kind == "live")
            if job.kind == "link":
                await self._link(job, ctx, report)
            elif job.kind == "live":
                await self._live(job, ctx, report)
            else:
                await self._media(job, ctx, report)
        finally:
            self.d.scratch.remove(workdir)

    async def _persona(self, job: Job) -> str:
        try:
            return await self.d.prefs.persona(job.user_id) if self.d.prefs is not None else M.DEFAULT
        except Exception:
            log.exception("could not read the personality setting")
            return M.DEFAULT

    async def _pref(self, job: Job, key: str) -> bool:
        if self.d.prefs is None:
            from ..bot.prefs import DEFAULTS
            return DEFAULTS[key]
        return await self.d.prefs.get(job.user_id, key)

    async def _link_mode(self, job: Job) -> str:
        """🧹 Delete my link: "delete", "caption" (🔗 tucked in the caption) or "keep"."""
        if self.d.prefs is not None and hasattr(self.d.prefs, "link_mode"):
            return await self._safe(self.d.prefs.link_mode(job.user_id)) or "delete"
        return "delete" if await self._pref(job, "delete_link") else "keep"

    async def _with_source(self, job: Job, caption: str) -> str:
        """🔗 Their link, tucked at the end of the caption (only on what they get: never in the cache or a share)."""
        url = job.payload.get("url")
        if not url or job.payload.get("inline") or await self._link_mode(job) != "caption":
            return caption
        link = f'<a href="{html.escape(url, quote=True)}">{html.escape(M.SOURCE_LINK, quote=False)}</a>'
        return f"{caption}\n{link}" if caption else link

    async def _after_delivery(self, job: Job, files: list, caption: str, message_ids: list[int],
                              plain_caption: str | None = None) -> None:
        if job.payload.get("inline"):   # 📲 the placeholder in the other chat becomes the video
            from ..bot.inline import finish_inline
            await self._safe(finish_inline(self.d.api, job, files, caption))
            return
        wa = whatsapp_rows(files, self.d.settings.whatsapp_bytes) if self.d.settings.big_files else None
        blur_tok = None
        if self.d.blur is not None and self.d.prefs is not None and \
                await self._safe(self.d.prefs.spoiler_mode(job.user_id)) == "ask":   # 🕵️‍♀️ per video
            blur_tok = self.d.blur.offer(job.chat_id, files, caption)
        single = len(message_ids) == 1
        blur_rows = self.d.blur.rows(blur_tok) if blur_tok and single else []
        subs_rows = ((await self._safe(self.d.findsubs.offer(job, files, caption)) or [])
                     if self.d.findsubs else [])
        audio_rows = ((await self._safe(self.d.audio.offer(job, files, caption)) or [])
                      if self.d.audio and single else [])
        share_rows = ((await self._safe(self.d.sharing.offer(job.user_id, job.chat_id, files,
                                                             caption if plain_caption is None else plain_caption,
                                                             message_ids)) or [])
                      if self.d.sharing is not None else [])
        if single:   # 🔘 one rule for every button: it stays, or it goes after a while (bot/buttons.py)
            await self._safe(self._buttons().put(
                job.chat_id, message_ids[0],
                brief(share_rows, SHARE_S), stay(wa), stay(subs_rows), brief(audio_rows), brief(blur_rows)))
        elif blur_tok or share_rows:   # 🔘 an album can't carry buttons: ONE small note with both, on one line
            channel = ""
            if share_rows:
                ch = await self._safe(self.d.sharing.channel())
                channel = ch[1] if ch else ""
            text = (M.ALBUM_NOTE.format(channel=channel) if blur_tok and share_rows
                    else M.SHARE_PROMPT.format(channel=channel) if share_rows else M.BLUR_ALBUM)
            rows = pack(share_rows + (self.d.blur.rows(blur_tok) if blur_tok else []))
            note = await self._safe(self.d.api.send_text(job.chat_id, text, buttons=rows))
            if note and self.d.cleaner is not None:
                await self._safe(self.d.cleaner.later(job.chat_id, note, after=BRIEF_S if blur_tok else SHARE_S))
        if await self._link_mode(job) != "keep" and not job.payload.get("keep_message"):
            # the link, or the message with /trim, /convert or /audio (💬 Find subtitles keeps the video)
            if not await self.d.queue.pending_for_message(job.chat_id, job.message_id, job.id):
                await self._safe(self.d.api.delete(job.chat_id, job.message_id))
            if job.payload.get("source_message_id"):   # /trim as a reply to a video they uploaded themselves
                await self._safe(self.d.api.delete(job.chat_id, job.payload["source_message_id"]))

    async def _subs_file(self, job: Job, ctx: JobContext, report) -> None:
        await report("processing")
        subs = ctx.workdir / ("subs_in" + job.payload.get("subs_ext", ".srt"))
        if job.payload.get("subs_text"):
            subs.write_text(job.payload["subs_text"], encoding="utf-8")
        else:
            subs = await self.d.api.download_file(job.payload["subs_file_id"], subs)
        lang = job.payload.get("lang") or language_of(subs)
        item = as_file(subs, job.payload.get("video_name") or "subtitles", lang,
                       float(job.payload.get("offset") or 0), outdir=ctx.workdir)
        log.info("Subtitles: sending them as a file")
        sent = await self._send(job, FetchResult([item], subs_caption(lang, job.payload.get("base_caption", "")),
                                                 "local"), report, ctx)
        await self._after_delivery(job, sent, "", [f.message_id for f in sent if f.message_id])

    async def _link(self, job: Job, ctx: JobContext, report) -> None:
        url = job.payload["url"]
        if job.site == "reddit" and self.d.reddit_line is not None:   # 🟧 the next Reddit link waits its turn
            await self._safe(self.d.reddit_line.started())
        await report("checking")
        await ensure_public(url, self.d.resolve or system_resolve)
        if is_live_channel(url) or is_cam_site(url):
            raise InvalidInput(M.TRY_LIVE)   # a channel page or a cam site: only /live can record it
        source = self.d.router.route(url)
        if source.name == "generic":
            self._fact(job, domain=host_of(url))   # sites without their own downloader: remember the domain
        audio = bool(job.payload.get("audio"))           # /audio link: just the sound, as an MP3
        key = job.payload.get("cache_key") or source.normalize(url) + ("#audio" if audio else "")   # ♻️ torrents
        music = await self._pref(job, "tiktok_music") if source.name == "tiktok" and not audio else True
        if self.d.settings.cache_enabled:
            hit = await self.d.db.cache_get(key)
            kinds = [f["kind"] for f in hit[0]] if hit else []
            slideshow = any(k in ("photo", "document") for k in kinds)
            if hit and source.name == "tiktok" and slideshow and music and "audio" not in kinds:
                log.info("Cached slideshow has no music, but this person wants it: downloading again")
                hit = None
            if hit:
                files, caption = hit
                sent_files = [SentFile(kind=f["kind"], file_id=f["file_id"], size=f.get("size")) for f in files]
                if not music and slideshow:
                    sent_files = [f for f in sent_files if f.kind != "audio"]
                log.info("Cache hit: re-sending %s already on Telegram", _plural(len(sent_files), "file"))
                self._fact(job, cache_hit=True, files=len(sent_files))
                await report(sending_stage({f.kind for f in sent_files}))
                try:
                    shown = await self._with_source(job, caption)
                    ids = await deliver_cached(self.d.api, job.chat_id, sent_files, shown)
                    await self._count(job, [f.kind for f in sent_files], 0)
                    await self._after_delivery(job, sent_files, shown, ids, plain_caption=caption)
                    return
                except PermanentSendError as e:
                    # File IDs only work for the bot that uploaded them (e.g. after switching tokens):
                    # forget this entry and download the link again.
                    log.warning("Cached files were rejected by Telegram (%s); downloading again", e.reason[:120])
                    await self.d.db.cache_delete(key)
        t0 = time.monotonic()
        result = await source.fetch(url, ctx.workdir, ctx)
        downloaded = _bytes(i.path for i in result.items)
        if source.name == "torrent":   # torrent files keep their real titles: only say what kinds they are
            kinds = Counter(i.kind for i in result.items)
            order = ("video", "photo", "audio", "document")
            listed = ", ".join(f"{kinds[k]} {k}" for k in sorted(kinds, key=lambda k: (k not in order,
                                                                                   order.index(k) if k in order else 0, k)))
        else:
            listed = ", ".join(i.path.name for i in result.items)
        log.info("Downloaded %s (%s) with %s in %.0f s: %s", _plural(len(result.items), "file"),
                 _mb(i.path for i in result.items), source.name, time.monotonic() - t0, listed)
        if result.source == "tiktok" and not music and any(i.kind == "photo" for i in result.items):
            result.items = [i for i in result.items if i.kind != "audio"]
            log.info("Leaving out the slideshow music (this person's setting)")
        await report("processing")
        t0 = time.monotonic()
        # The slow line (torrents) never waits for, or holds up, the "one heavy job at a time" rule:
        # its ffmpeg runs at low priority beside everyone else's (an hour-long re-make can't block a TikTok).
        async with (contextlib.nullcontext() if ctx.low_priority else self.heavy):
            if audio:
                result.items = [await extract_audio(ctx, it) if it.kind in ("video", "animation") else it
                                for it in result.items if it.kind in ("video", "animation", "audio")]
                if not result.items:
                    raise InvalidInput(M.NO_AUDIO)
                result.cache_keys = [k + "#audio" for k in result.cache_keys]
            else:
                result.items = [await make_telegram_ready(ctx, it) for it in result.items]
        log.info("Processed in %.0f s -> %s", time.monotonic() - t0, _mb(i.path for i in result.items))
        shown = await self._with_source(job, result.caption)
        sent = await self._send(job, dataclasses.replace(result, caption=shown), report, ctx)
        if self.d.settings.cache_enabled and sent:
            for k in [key, *result.cache_keys]:
                await self.d.db.cache_put(k, [{"kind": f.kind, "file_id": f.file_id, **({"size": f.size} if f.size else {})} for f in sent],
                                          result.caption, self.d.clock())
        await self._count(job, [i.kind for i in result.items], downloaded)
        await self._after_delivery(job, sent, shown, [f.message_id for f in sent if f.message_id],
                                   plain_caption=result.caption)

    async def _live(self, job: Job, ctx: JobContext, report) -> None:
        """/live: record a stream (3:30, or 45 min with 🚀 Big files), then send it like any video: copied,
        never re-made, and in parts if it's past the limit."""
        url, seconds = job.payload["url"], int(job.payload["seconds"])
        self._extend(job, seconds + self.d.settings.timeout_live_extra_s)   # recording + time to finish
        await ensure_public(url, self.d.resolve or system_resolve)
        await report("recording")
        t0 = time.monotonic()

        async def tick() -> None:   # streamlink shows no progress: estimate it from the clock
            while True:
                await asyncio.sleep(5)
                if ctx.progress is not None:
                    await ctx.progress(min(99.0, (time.monotonic() - t0) / seconds * 100))
        ticker = asyncio.create_task(tick())
        stop = self.live_stops.start(job.id, job.user_id)   # ⏹ Stop and send / /livestop
        try:
            rec = await self._record_any(ctx, url, seconds, stop)
        finally:
            ticker.cancel()
            self.live_stops.done(job.id)
        src = rec.path
        log.info("Recorded %.0f s of a live stream (%s)", time.monotonic() - t0, _mb([src]))
        await report("processing")
        async with self.heavy:
            item = await make_telegram_ready(ctx, MediaItem(src, "video"), max_duration=rec.max_seconds or seconds)
            items = await split_parts(ctx, item, self.d.settings.max_upload_bytes)
        caption = live_caption(url, rec.author, rec.title)
        sent = await self._send(job, FetchResult(items, caption, "live"), report, ctx)
        await self._count(job, [i.kind for i in items], src.stat().st_size if src.exists() else 0)
        await self._after_delivery(job, sent, caption, [f.message_id for f in sent if f.message_id])

    async def _record_any(self, ctx: JobContext, url: str, seconds: int, stop):
        """🔴 Every way to record a live, in order: streamlink, then yt-dlp (plan B), then the page scan (plan C)."""
        async def check(stream: str) -> None:   # a stream address gets the same home-network check as the link
            await ensure_public(stream, self.d.resolve or system_resolve)
        try:
            return await record_live(ctx.runner, url, ctx.workdir, seconds, stop=stop)
        except Unsupported:
            log.info("streamlink can't record this site: trying yt-dlp")
        try:
            return await record_live_ytdlp(ctx.runner, url, ctx.workdir, seconds, stop=stop, check=check)
        except (Unsupported, ToolFailed) as e:
            log.info("yt-dlp can't record it either (%s): reading the page", type(e).__name__)
            first = e
        rec = await record_from_page(ctx.runner, ctx.http, url, ctx.workdir, seconds, stop=stop, check=check)
        if rec is None:
            raise Unsupported("no recorder found a stream") from first
        return rec

    async def _media(self, job: Job, ctx: JobContext, report) -> None:
        if job.kind == "subs" and job.payload.get("sub_style") == "attach":
            await self._subs_file(job, ctx, report)   # 📎 just the file: no video to download or re-make
            return
        await report("downloading")
        src = await self.d.api.download_file(job.payload["file_id"], ctx.workdir / "input")
        log.info("Downloaded input video from Telegram (%s)", _mb([src]))
        await report("processing")
        if job.kind == "subs":   # 💬 long and low-priority: not under the heavy lock, so others keep moving
            subs = ctx.workdir / ("subs_in" + job.payload.get("subs_ext", ".srt"))
            if job.payload.get("subs_text"):   # 💬 Find subtitles: they came from OpenSubtitles
                subs.write_text(job.payload["subs_text"], encoding="utf-8")
            else:
                subs = await self.d.api.download_file(job.payload["subs_file_id"], subs)
            item = await burn(ctx, src, subs, float(job.payload.get("offset") or 0))
            lang = job.payload.get("lang") or language_of(subs)
            sent = await self._send(job, FetchResult([item], subs_caption(lang, job.payload.get("base_caption", "")),
                                                     "local"), report, ctx)
            await self._count(job, [item.kind], src.stat().st_size if src.exists() else 0)
            await self._after_delivery(job, sent, "", [f.message_id for f in sent if f.message_id])
            return
        async with self.heavy:
            if job.kind == "audio":
                item = await extract_audio(ctx, MediaItem(src, "video"))
            elif job.kind == "trim":
                info = await probe(ctx.runner, src, timeout=ctx.settings.timeout_probe_s)
                p = job.payload
                item = await trim(ctx, src, TrimSpec(p["start"], p["end"], p["exact"]), info.duration, info=info)
            else:
                item = await convert(ctx, src)
        caption = job.payload.get("caption", "")   # 🎧 the audio keeps the video's caption; edits come back bare
        sent = await self._send(job, FetchResult([item], caption, "local"), report, ctx)
        await self._count(job, [item.kind], src.stat().st_size if src.exists() else 0)
        await self._after_delivery(job, sent, caption, [f.message_id for f in sent if f.message_id])

    def _extend(self, job: Job, seconds: float) -> None:
        """Give this job at least `seconds` more from now (never shortens it)."""
        deadline = self._facts.get(job.id, {}).get("deadline")
        if deadline is None:
            return
        target = asyncio.get_running_loop().time() + seconds
        if deadline.when() is None or target > deadline.when():
            deadline.reschedule(target)

    def _fact(self, job: Job, **kw) -> None:
        if job.id in self._facts:
            self._facts[job.id].update(kw)

    async def _measure(self, job: Job, ok: bool, failure: str | None, total_s: float, facts: dict) -> None:
        """Save this job's timing record, and tell the boss if its site keeps failing."""
        timer = facts["timer"]
        timer.stop()
        kind = "audio" if job.payload.get("audio") else job.kind
        await self.d.db.metric_add(dict(
            finished_at=self.d.clock(), site=job.site, kind=kind, ok=int(ok), total_s=round(total_s, 1),
            **timer.totals(), bytes_in=facts["bytes_in"], bytes_out=facts["bytes_out"],
            compressed=int(timer.compressed), cache_hit=int(facts["cache_hit"]), files=facts["files"],
            error=None if ok else failure, domain=facts["domain"]))
        if not ok and job.site not in ("local", "live"):
            await self._broken_alert(job.site)
        if ok:
            await self._milestone()
            await self._user_milestone(job)

    async def _user_milestone(self, job: Job) -> None:
        """🎉 for the person themselves at 10, 50, 100, … of their own downloads (old-bot numbers count;
        milestones already passed before this existed are skipped). They can turn it off in /settings."""
        if job.site == "local" or not await self._pref(job, "milestones"):
            return
        profile = await self.d.db.user_profile(job.user_id) or {}
        total = int(profile.get("downloads") or 0)
        key = f"milestone_user:{job.user_id}"
        last = await self.d.db.kv_get(key)
        if last is None:
            await self.d.db.kv_set(key, str(milestone_crossed(0, total, USER_MILESTONES) or 0))
            return
        hit = milestone_crossed(int(last), total, USER_MILESTONES)
        if hit:
            await self.d.db.kv_set(key, str(hit))
            await self.d.api.send_text(job.chat_id, M.MILESTONE.format(n=f"{hit:,}"))

    async def _milestone(self) -> None:
        """🎉 when the all-time total passes 100, 500, 1,000, … (each one announced once)."""
        total = await self.d.db.total_downloads()
        last = await self.d.db.kv_get("milestone")
        if last is None:   # first time: note where we are, so old totals don't trigger a fake party
            await self.d.db.kv_set("milestone", str(milestone_crossed(0, total) or 0))
            return
        hit = milestone_crossed(int(last), total)
        if hit:
            await self.d.db.kv_set("milestone", str(hit))
            log.info("Milestone: %d downloads", hit)
            await self.d.notifier.admin(f"🎉 pochi just delivered her {hit:,}th download!! thank u for "
                                        f"keeping me busy, boss~ 💕")

    async def _broken_alert(self, site: str) -> None:
        text = broken_alert(site, [dict(r) for r in await self.d.db.metrics_recent(site, BROKEN_AFTER)])
        if text is None:
            return
        key, now = f"broken_alert:{site}", self.d.clock()
        last = await self.d.db.kv_get(key)
        if last and now - float(last) < 6 * 3600:   # at most one alert per site every 6 hours
            return
        await self.d.db.kv_set(key, str(now))
        log.warning("%s", text.splitlines()[0].lstrip("⚠️ ").encode("ascii", "replace").decode())
        await self.d.notifier.for_a_while(text)   # gone after 6 hours (it's in pochi-logs too)

    async def _count(self, job: Job, kinds: list[str], nbytes: int) -> None:
        """Per-user totals for /info (v1's videos/images sent and total downloaded)."""
        self._fact(job, bytes_in=nbytes)
        videos = sum(k in ("video", "animation") for k in kinds)
        images = sum(k == "photo" for k in kinds)
        await self._safe(self.d.db.user_delivered(job.user_id, videos=videos, images=images,
                                                  others=len(kinds) - videos - images, nbytes=nbytes))

    async def _send(self, job: Job, result: FetchResult, report, ctx: JobContext | None = None) -> list:
        kinds = {i.kind for i in result.items}
        await report(sending_stage(kinds))
        log.info("Uploading %s (%s) to Telegram...", _plural(len(result.items), "file"),
                 _mb(i.path for i in result.items))
        for item, new in zip(result.items, pochi_names(job.id, [i.path for i in result.items])):
            if is_subtitle(item.path):   # 📎 a subtitle keeps its name ("Movie.es.srt"): players match by it
                continue
            if item.path != new:          # POCHI<JOBID>: nothing in the file name points back to the post
                item.path = item.path.rename(new)
        if ctx is not None:   # 🎬 length, shape and a preview go with every video (never 0:00 / black)
            result.items = [await add_details(ctx, i) for i in result.items]
        self._fact(job, bytes_out=sum(i.path.stat().st_size for i in result.items if i.path.exists()),
                   files=len(result.items))
        t0 = time.monotonic()
        limit = send_timeout(self.d.settings, sum(i.path.stat().st_size for i in result.items if i.path.exists()))
        self._extend(job, limit + 30)   # a 2 GB upload can take a while (🚀 big files)
        sent = await asyncio.wait_for(deliver(self.d.api, job.chat_id, result), limit)
        log.info("Uploaded in %.0f s", time.monotonic() - t0)
        return sent

    # ---- worker --------------------------------------------------------
    async def _is_ready(self, job: Job) -> bool:
        if job.site == "instagram":
            return await self.d.ig_guard.is_ready()
        if job.site == "reddit" and self.d.reddit_line is not None:   # 🟧 not during a pause, and spaced
            return await self.d.reddit_line.is_ready()
        return True

    async def refresh_ig_waits(self) -> int:
        """Keep every waiting Instagram (and 🟧 Reddit) link's 'should arrive around …' current. Returns edits."""
        edits = 0
        sites = ["instagram"] + (["reddit"] if self.d.reddit_line is not None else [])
        alive = set()
        for site in sites:
            jobs = await self.d.queue.queued_for_site(site)
            running = await self.d.queue.waiting_for_site(site) - len(jobs)
            alive |= {j.id for j in jobs}
            for i, job in enumerate(jobs):
                if not job.status_message_id:
                    continue
                wait = await self._wait_for(job, i + running)
                if site == "reddit" and not wait:
                    continue   # it goes now: its own status takes over
                pos = await self.d.queue.position(job.id) or 1
                with M.speaking(await self._persona(job)):
                    text = M.queue_message(pos, wait, self.d.clock(), site=site)
                if (job.payload or {}).get("moment"):   # 💕 Pochi's moment line stays on top
                    text = f"{job.payload['moment']}\n{text}"
                if self._eta_shown.get(job.id) == text or not await self.d.queue.is_queued(job.id):
                    continue
                self._eta_shown[job.id] = text
                await self._safe(self.d.api.edit_text(job.chat_id, job.status_message_id, text))
                edits += 1
        self._eta_shown = {k: v for k, v in self._eta_shown.items() if k in alive}
        return edits

    async def eta_loop(self, stop: asyncio.Event, every_s: float = 120) -> None:
        while not stop.is_set():
            try:
                await asyncio.wait_for(stop.wait(), timeout=every_s)
            except asyncio.TimeoutError:
                await self._safe(self.refresh_ig_waits())

    def _buttons(self):
        if self.d.buttons is None:   # tests: a board without timers being swept
            from ..bot.buttons import Buttons
            return Buttons(self.d.db, self.d.api, clock=self.d.clock)
        return self.d.buttons

    def ready_for(self, lane: str):
        """'live' takes /live jobs, 'torrent' finished torrents (🏴‍☠️), 'main' everything else."""
        async def ready(job: Job) -> bool:
            return lane_of(job) == lane and await self._is_ready(job)
        return ready

    async def worker_loop(self, stop: asyncio.Event, lane: str = "main") -> None:
        log.info("worker started (%s lane)", lane)
        ready = self.ready_for(lane)
        while not stop.is_set():
            try:
                job = await self.d.queue.claim_next(ready)
            except Exception:
                log.exception("queue error")
                job = None
            if job is not None:
                self.active += 1
                try:
                    await self.run(job)
                finally:
                    self.active -= 1
                    self.after_job()
                continue
            self.d.queue.wakeup.clear()
            try:
                await asyncio.wait_for(self.d.queue.wakeup.wait(), timeout=5)
            except asyncio.TimeoutError:
                pass
        log.info("worker stopped (%s lane)", lane)
