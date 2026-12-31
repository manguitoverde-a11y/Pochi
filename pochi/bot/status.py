"""Status message texts and the reporter that edits one message per job (works on TelegramApi)."""
from __future__ import annotations

import asyncio
import html
import contextlib
import logging
import random
import time
from dataclasses import dataclass, field

from ..core.models import Job
from ..delivery.telegram import PermanentSendError
from ..guards.instagram import IgStatus
from ..text import messages as M

log = logging.getLogger(__name__)

# v1's "rich presence": the chat header shows what the bot is doing.
# What shows at the top of the chat while Pochi works ("recording video…", "choosing a sticker…", ...).
ACTIONS = {"checking": "typing", "downloading": "record_video", "processing": "record_video",
           "recording": "record_video_note", "compressing": "choose_sticker", "sending": "upload_video",
           "sending_photo": "upload_photo", "sending_audio": "upload_voice", "sending_document": "upload_document"}
AUDIO_ACTIONS = {"downloading": "record_voice", "processing": "record_voice"}   # /audio jobs


# 🐝 Busy Pochi: now and then she slips into another status for a moment, so she looks swamped.
BUSY_ACTIONS = ("typing", "choose_sticker", "upload_photo", "record_voice", "upload_document")
BUSY_EVERY = (3, 5)   # refreshes between fun ones (about 12-20 s)


def sending_stage(kinds: set) -> str:
    """The right "sending…" status for what's going out (photos with their music are still photos)."""
    if not kinds or kinds & {"video", "animation"}:
        return "sending"
    if "photo" in kinds:
        return "sending_photo"
    if kinds == {"audio"}:
        return "sending_audio"
    if kinds == {"document"}:
        return "sending_document"
    return "sending"


def action_for(stage: str, job: Job) -> str | None:
    is_audio = job.kind == "audio" or bool((job.payload or {}).get("audio"))
    return (AUDIO_ACTIONS.get(stage) if is_audio else None) or ACTIONS.get(stage)
ACTION_INTERVAL_S = 4.0   # Telegram clears a chat action after ~5 s, so keep refreshing it

STAGES = {"downloading": "DOWNLOADING", "processing": "PROCESSING", "sending": "SENDING", "recording": "RECORDING",
          "compressing": "COMPRESSING", "sending_photo": "SENDING", "sending_audio": "SENDING",
          "sending_document": "SENDING", "checking": "WORKING"}   # message names, looked up in the person's personality


def queued_text(position: int, ig_wait_s: float | None, site: str = "instagram") -> str:
    return M.queue_message(position, ig_wait_s, time.time(), site=site)




def progress_bar(pct: float, cells: int = 10) -> str:
    """💗💗💗💗🤍🤍🤍🤍🤍🤍 42% for Pochi, ▰▰▰▰▱▱▱▱▱▱ 42% for the Concierge."""
    pct = max(0.0, min(100.0, pct))
    full = int(pct // (100 / cells))
    return M.PROGRESS_ON * full + M.PROGRESS_OFF * (cells - full) + f" {pct:.0f}%"


def time_left(seconds: float) -> str:
    """90 -> 'about 2 min', 4800 -> 'about 1 h 20 min' (in the boss's language)."""
    mins = max(1, round(seconds / 60))
    if mins < 60:
        return M.TIME_ABOUT_MIN.format(m=mins)
    h, m = divmod(mins, 60)
    return M.TIME_ABOUT_HM.format(h=h, m=m) if m else M.TIME_ABOUT_H.format(h=h)


def stage_text(stage: str, seed: str | None = None) -> str:
    """A step's message. Pochi has a pool of lines per step: she picks one per job (the seed), so it
    doesn't change every time the progress bar updates, but varies from job to job."""
    key = STAGES.get(stage, "WORKING")
    if seed and M.ai is not None:   # 🧠 a fresh AI line, kept for this job's whole step
        memo = (seed, stage, M.persona_var.get())
        if memo not in _AI_STAGE:
            _AI_STAGE[memo] = M.ai.take(M.persona_var.get(), key) if M.persona_var.get() != "normal" else None
            while len(_AI_STAGE) > 500:
                _AI_STAGE.pop(next(iter(_AI_STAGE)))
        if _AI_STAGE[memo]:
            return _AI_STAGE[memo]
    lines = M.pool(key)
    if not seed:
        return M.choose(lines)
    memo = (seed, stage, M.persona_var.get(), M.language)   # 🔁 one line per job, a different one for each new job
    if memo not in _STAGE:
        _STAGE[memo] = M.choose(lines)
        while len(_STAGE) > 500:
            _STAGE.pop(next(iter(_STAGE)))
    return _STAGE[memo]


_AI_STAGE: dict[tuple, str | None] = {}   # (job, step, personality) -> the AI line it got
_STAGE: dict[tuple, str] = {}             # (job, step, personality, language) -> its saved line


@dataclass
class StatusSnapshot:
    queued: int
    running: int
    own_jobs: list[tuple[str, str]]
    ig: IgStatus
    uptime_s: float = 0
    versions: dict[str, str] = field(default_factory=dict)
    tz_offset_s: float | None = None    # None = local time of the Pi
    ig_budget: int = 40
    ig_paused: str | None = None
    ig_stranger_until: float | None = None   # 🔓 cookie-less tries rest until then (boss only)        # ⏸️ her Instagram account paused ("boss" or "auto")


def _clock(ts: float, tz_offset_s: float | None) -> str:
    t = time.gmtime(ts + tz_offset_s) if tz_offset_s is not None else time.localtime(ts)
    return time.strftime("%H:%M", t)


def _ig_lines(ig: IgStatus, tz: float | None, budget: int) -> list[str]:
    n = {"used": ig.used_today, "budget": budget}
    if ig.state == "needs_cookies":
        return [M.STATUS_IG_COOKIES]
    if ig.state == "cooling" and ig.until:
        return [M.STATUS_IG_COOLING.format(time=_clock(ig.until, tz), **n)]
    if ig.state == "budget" and ig.until:
        return [M.STATUS_IG_BUDGET.format(time=_clock(ig.until, tz), **n)]
    return [M.STATUS_IG_OK.format(**n)]


def format_status(s: StatusSnapshot, is_admin: bool) -> str:
    """Short lines so nothing wraps on a phone, in the person's voice (💅 Pochi or 🎩 the Concierge)."""
    states = {"queued": M.STATUS_QUEUED, "running": M.STATUS_RUNNING}
    lines = [M.STATUS_TITLE, M.STATUS_QUEUE.format(queued=s.queued, running=s.running)]
    if s.own_jobs:
        lines += [M.STATUS_MINE] + [f"  {jid} · {states.get(st, st)}" for jid, st in s.own_jobs]
    else:
        lines.append(M.STATUS_MINE_NONE)
    lines += _ig_lines(s.ig, s.tz_offset_s, s.ig_budget)
    if s.ig_paused:
        lines.append(M.STATUS_IG_PAUSED)
    if is_admin:   # 🔓 does she try without the account? (the boss's view only)
        lines.append(M.STATUS_IG_STRANGER_REST.format(time=_clock(s.ig_stranger_until, s.tz_offset_s))
                     if s.ig_stranger_until else M.STATUS_IG_STRANGER_ON)
    if is_admin:
        h, rem = divmod(int(s.uptime_s), 3600)
        lines.append(M.STATUS_UPTIME.format(h=h, m=rem // 60))
        if s.versions:
            lines += [M.STATUS_TOOLS] + [f"  {k} {v}" for k, v in s.versions.items()]
    return "\n".join(lines)


class ChatStatusReporter:
    """Edits the job's status message through stages; deletes it on success; shows the error on failure.
    While a job runs it also keeps a chat action (rich presence) visible: recording → uploading video."""

    def __init__(self, api, action_interval: float = ACTION_INTERVAL_S, cleaner=None, busy: bool = True,
                 rng=None, clock=time.monotonic):
        self.api = api
        self.busy, self.rng, self.clock = busy, rng or random.Random(), clock
        self._began: dict[tuple[str, str], tuple[float, float]] = {}   # (job, step) -> (when, % then)
        self.cleaner = cleaner   # failed downloads are tidied away with their link
        self.interval = action_interval
        self._action: dict[str, str] = {}
        self._tasks: dict[str, asyncio.Task] = {}

    async def _presence(self, job: Job) -> None:
        until_fun = self.rng.randint(*BUSY_EVERY)
        while job.id in self._action:
            action = self._action[job.id]
            if self.busy and not action.startswith("upload_"):   # never while sending: that one stays honest
                until_fun -= 1
                if until_fun <= 0:
                    action = self.rng.choice([a for a in BUSY_ACTIONS if a != action])
                    until_fun = self.rng.randint(*BUSY_EVERY)
            try:
                await self.api.send_chat_action(job.chat_id, action)
            except asyncio.CancelledError:
                raise
            except Exception:
                log.debug("chat action failed (ignored)")
            await asyncio.sleep(self.interval)

    @staticmethod
    def _inline(job: Job) -> str | None:
        """📲 An inline job: its status lives in the placeholder message in the other chat."""
        return (job.payload or {}).get("inline")

    def _set_action(self, job: Job, stage: str) -> None:
        action = action_for(stage, job)
        if action is None or self._inline(job):
            return
        self._action[job.id] = action
        task = self._tasks.get(job.id)
        if task is None or task.done():
            self._tasks[job.id] = asyncio.create_task(self._presence(job), name=f"presence-{job.id}")

    async def stop(self, job: Job) -> None:
        self._action.pop(job.id, None)
        task = self._tasks.pop(job.id, None)
        if task is not None:
            task.cancel()
            with contextlib.suppress(asyncio.CancelledError, Exception):
                await task

    @staticmethod
    def _buttons(job: Job, stage: str) -> dict:
        """While recording a live: the ⏹ Stop and send button (every edit has to carry it, or it disappears)."""
        return {"buttons": [[(M.STOP_BUTTON, f"livestop:{job.id}")]]} if stage == "recording" else {}

    async def _edit_status(self, job: Job, text: str, **kw) -> None:
        """Edit the job's status message; if it's gone (deleted or tidied), stop trying and let the job go on."""
        try:
            await self.api.edit_text(job.chat_id, job.status_message_id, text, **kw)
        except PermanentSendError as e:
            if "not found" not in str(e).lower():
                raise
            log.info("Status message for %s is gone; the job goes on without it", job.id)
            job.status_message_id = None

    @staticmethod
    def _top(job: Job, text: str) -> str:
        """💕 Pochi's moment line (when the job has one) stays on top of every step."""
        moment = (job.payload or {}).get("moment")
        return f"{moment}\n{text}" if moment else text

    async def stage(self, job: Job, stage: str) -> None:
        self._set_action(job, stage)
        if self._inline(job):
            await self.api.edit_inline_text(self._inline(job), stage_text(stage, seed=job.id))
        elif job.status_message_id:
            await self._edit_status(job, self._top(job, stage_text(stage, seed=job.id)), **self._buttons(job, stage))

    def _left(self, job: Job, stage: str, pct: float) -> str:
        """⏳ 'about 35 min left' from how fast it's gone so far ('' while it's too early to tell)."""
        now = self.clock()
        t0, p0 = self._began.setdefault((job.id, stage), (now, pct))
        if pct - p0 < 2 or now - t0 < 20 or pct >= 100:
            return ""
        left = time_left((now - t0) / (pct - p0) * (100 - pct))
        return "\n⏳ " + M.TIME_LEFT.format(left=left)

    async def progress(self, job: Job, stage: str, pct: float) -> None:
        self._set_action(job, stage)
        text = f"{stage_text(stage, seed=job.id)}\n{progress_bar(pct)}{self._left(job, stage, pct)}"
        if self._inline(job):
            await self.api.edit_inline_text(self._inline(job), text)
        elif job.status_message_id:
            await self._edit_status(job, self._top(job, text), **self._buttons(job, stage))

    async def waiting(self, job: Job, text: str) -> None:
        """Back in line (Instagram is resting): show when it should come."""
        await self.stop(job)
        with contextlib.suppress(Exception):
            await self.api.send_chat_action(job.chat_id, "find_location")   # looking for a way in 🗺️
        if self._inline(job):
            await self.api.edit_inline_text(self._inline(job), text)
        elif job.status_message_id:
            await self.api.edit_text(job.chat_id, job.status_message_id, self._top(job, text))

    async def done(self, job: Job) -> None:
        self._forget(job)
        await self.stop(job)
        if job.status_message_id:
            await self.api.delete(job.chat_id, job.status_message_id)

    def _forget(self, job: Job) -> None:
        for key in [k for k in self._began if k[0] == job.id]:
            del self._began[key]

    link_mode = None   # async (user id) -> "delete" | "caption" | "keep" (🧹 Delete my link), set by the app

    async def failed(self, job: Job, text: str) -> None:
        self._forget(job)
        await self.stop(job)
        msg = f"{M.FAILED_PREFIX}{text}"
        url = (job.payload or {}).get("url")
        if url and job.kind == "link" and job.site != "torrent" and not self._inline(job):
            await self._failed_link(job, msg, url)
            return
        if self._inline(job):   # the placeholder in the other chat says what went wrong (and stays)
            await self.api.edit_inline_text(self._inline(job), msg)
            return
        if job.status_message_id:
            await self.api.edit_text(job.chat_id, job.status_message_id, msg)
            shown = job.status_message_id
        else:
            shown = await self.api.send_text(job.chat_id, msg, reply_to=job.message_id)
        if self.cleaner is not None:
            await self.cleaner.later(job.chat_id, shown, job.message_id)


    async def _failed_link(self, job: Job, msg: str, url: str) -> None:
        """🧱 A wall of videos: the failed link leaves the chat, and lives on inside a note that stays, ready to
        retry. A fresh note, not the edited status: a reply to a deleted message would show "Deleted message"."""
        note = f'{html.escape(msg, quote=False)}\n<a href="{html.escape(url, quote=True)}">{html.escape(M.FAILED_LINK, quote=False)}</a>'
        try:
            await self.api.send_text(job.chat_id, note, html=True)
        except Exception:   # Telegram refused it (a very odd link?): the plain error instead, tidied as before
            log.warning("failed-link note refused, sending the plain error")
            shown = await self.api.send_text(job.chat_id, msg, reply_to=job.message_id)
            if self.cleaner is not None:
                await self.cleaner.later(job.chat_id, shown, job.status_message_id)
            return
        mode = "delete"
        if self.link_mode is not None:
            with contextlib.suppress(Exception):
                mode = await self.link_mode(job.user_id)
        for mid in ([job.status_message_id] if job.status_message_id else []) + \
                   ([job.message_id] if mode != "keep" else []):
            with contextlib.suppress(Exception):
                await self.api.delete(job.chat_id, mid)


class AdminNotifier:
    def __init__(self, api, admin_id: int, cleaner=None):
        self.api, self.admin_id, self.cleaner = api, admin_id, cleaner

    async def admin(self, text: str) -> int:
        """A note that stays (milestones, warnings)."""
        return await self.api.send_text(self.admin_id, text)

    async def for_a_while(self, text: str, hours: float = 6) -> int:
        """A warning worth reading later, that still doesn't stay forever (a site keeps failing)."""
        mid = await self.api.send_text(self.admin_id, text)
        if self.cleaner is not None:
            await self.cleaner.later(self.admin_id, mid, after=hours * 3600)
        return mid

    async def passing(self, text: str) -> int:
        """A note that tidies itself away like everything else ("the AI is ready")."""
        mid = await self.api.send_text(self.admin_id, text)
        if self.cleaner is not None:
            await self.cleaner.later(self.admin_id, mid)
        return mid
