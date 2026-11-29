"""/trim and /convert on videos the user sends (caption) or replies to."""
from __future__ import annotations

import time

from aiogram import Router
from aiogram.types import Message

from ..core.errors import TooLarge
from ..core.models import Job, new_job_id
from ..processors.trim import parse_trim
from .parsing import media_target_error, parse_media_command
from .state import AppState
from .status import queued_text

router = Router(name="media")


def video_of(m: Message | None) -> tuple[str, int | None] | None:
    if m is None:
        return None
    if m.video:
        return m.video.file_id, m.video.file_size
    if m.video_note:
        return m.video_note.file_id, m.video_note.file_size
    if m.animation:
        return m.animation.file_id, m.animation.file_size
    d = m.document
    if d and (d.mime_type or "").startswith("video/"):
        return d.file_id, d.file_size
    return None


def _has_media_command(m: Message) -> bool:
    return parse_media_command(m.caption if m.caption is not None else m.text) is not None


@router.message(_has_media_command)
async def media_command(message: Message, app: AppState) -> None:
    cmd, args = parse_media_command(message.caption if message.caption is not None else message.text)
    target = message if video_of(message) else message.reply_to_message
    vid = video_of(target)
    err = media_target_error(vid is not None)
    if err:
        await message.reply(err)
        return
    file_id, size = vid
    limit = app.settings.max_download_bytes
    if size and size > limit:
        await message.reply(TooLarge(size, limit_mb=round(limit / 1e6)).user_message
                            + " I can only /trim or /convert videos up to that size.")
        return
    payload: dict = {"file_id": file_id, "file_size": size}
    if cmd == "trim":
        try:
            spec = parse_trim(args)
        except ValueError as e:
            await message.reply(str(e))
            return
        payload.update(start=spec.start, end=spec.end, exact=spec.exact)
    job = Job(id=new_job_id(), user_id=message.from_user.id, chat_id=message.chat.id,
              message_id=message.message_id, kind=cmd, payload=payload, site="local")
    queued, running = await app.queue.counts()
    note = " (exact cut — this is slower)" if payload.get("exact") else ""
    status = await message.reply(queued_text(queued + running + 1, None) + note)
    job.status_message_id = status.message_id
    await app.queue.enqueue(job)
    await app.db.user_seen(job.user_id, time.time(), request=True)
