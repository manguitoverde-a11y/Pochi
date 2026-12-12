"""/trim, /convert and /audio on videos the user sends (caption) or replies to; /audio also takes links."""
from __future__ import annotations

import time

from aiogram import Router
from aiogram.types import Message

from ..text import messages as M
from ..core.models import Job, new_job_id
from ..processors.trim import parse_trim
from ..text.urls import extract_urls
from .parsing import audio_source, media_target_error, parse_media_command
from .routes_links import enqueue_links
from .autodelete import keep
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
    if cmd == "audio":
        reply = message.reply_to_message
        reply_text = (reply.text or reply.caption) if reply else None
        reply_ents = ((reply.entities or reply.caption_entities) or []) if reply else []
        reply_urls = extract_urls(reply_text, [e.url for e in reply_ents if e.type == "text_link" and e.url]) \
            if reply_text else []
        use = audio_source(extract_urls(args, []), own_video=video_of(message) is not None,
                           reply_video=video_of(reply) is not None, reply_urls=reply_urls)
        if use is None:
            await message.reply(M.AUDIO_USAGE)
            return
        if use in ("links", "reply_links"):
            await enqueue_links(message, app, extract_urls(args, []) if use == "links" else reply_urls, audio=True)
            return
    target = message if video_of(message) else message.reply_to_message
    vid = video_of(target)
    err = media_target_error(vid is not None)
    if err:
        await message.reply(err)
        return
    file_id, size = vid
    limit = app.settings.max_download_bytes
    if size and size > limit:
        await message.reply(M.EDIT_TOO_BIG.format(limit=round(limit / 1e6)))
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
    pos = queued + running + 1
    status = await message.reply(M.queued_exact(pos) if payload.get("exact") else queued_text(pos, None))
    job.status_message_id = status.message_id
    await app.queue.enqueue(job)
    keep()   # the status message and the video stay until the job is done
    await app.db.user_seen(job.user_id, time.time(), request=True)
