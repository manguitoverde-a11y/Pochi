"""Status message texts and the reporter that edits one message per job (works on TelegramApi)."""
from __future__ import annotations

import math
import time
from dataclasses import dataclass, field

from ..core.models import Job
from ..guards.instagram import IgStatus

STAGES = {"downloading": "⬇️ Downloading…", "processing": "⚙️ Processing…", "sending": "📤 Sending…",
          "compressing": "🗜 Compressing to fit Telegram's 50 MB limit (this can take a while)…"}


def _mins(seconds: float) -> int:
    return max(1, math.ceil(seconds / 60))


def queued_text(position: int, ig_wait_s: float | None) -> str:
    text = f"⏳ Queued — #{position}"
    if ig_wait_s:
        text += f" · Instagram in ~{_mins(ig_wait_s)} min"
    return text


def stage_text(stage: str) -> str:
    return STAGES.get(stage, "⏳ Working…")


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


def _clock(ts: float, tz_offset_s: float | None) -> str:
    t = time.gmtime(ts + tz_offset_s) if tz_offset_s is not None else time.localtime(ts)
    return time.strftime("%H:%M", t)


def _ig_line(ig: IgStatus, tz: float | None, budget: int) -> str:
    used = f" · {ig.used_today}/{budget} today"
    if ig.state == "needs_cookies":
        return "Instagram: needs cookies (paused)"
    if ig.state == "cooling" and ig.until:
        return f"Instagram: cooling down until {_clock(ig.until, tz)}" + used
    if ig.state == "budget" and ig.until:
        return f"Instagram: daily limit reached, back at {_clock(ig.until, tz)}" + used
    return "Instagram: ok" + used


def format_status(s: StatusSnapshot, is_admin: bool) -> str:
    lines = [f"Queue: {s.queued} waiting, {s.running} running"]
    if s.own_jobs:
        lines.append("Your jobs: " + ", ".join(f"{jid} ({st})" for jid, st in s.own_jobs))
    else:
        lines.append("Your jobs: none")
    lines.append(_ig_line(s.ig, s.tz_offset_s, s.ig_budget))
    if is_admin:
        h, rem = divmod(int(s.uptime_s), 3600)
        lines.append(f"Uptime: {h}h {rem // 60}m")
        if s.versions:
            lines.append("Versions: " + ", ".join(f"{k} {v}" for k, v in s.versions.items()))
    return "\n".join(lines)


class ChatStatusReporter:
    """Edits the job's status message through stages; deletes it on success; shows the error on failure."""

    def __init__(self, api):
        self.api = api

    async def stage(self, job: Job, stage: str) -> None:
        if job.status_message_id:
            await self.api.edit_text(job.chat_id, job.status_message_id, stage_text(stage))

    async def done(self, job: Job) -> None:
        if job.status_message_id:
            await self.api.delete(job.chat_id, job.status_message_id)

    async def failed(self, job: Job, text: str) -> None:
        msg = f"❌ {text}"
        if job.status_message_id:
            await self.api.edit_text(job.chat_id, job.status_message_id, msg)
        else:
            await self.api.send_text(job.chat_id, msg, reply_to=job.message_id)


class AdminNotifier:
    def __init__(self, api, admin_id: int):
        self.api, self.admin_id = api, admin_id

    async def admin(self, text: str) -> None:
        await self.api.send_text(self.admin_id, text)
