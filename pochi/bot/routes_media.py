"""/trim, /convert and /audio on videos the user sends (caption) or replies to; /audio also takes links."""
from __future__ import annotations

import time
from pathlib import Path

from aiogram import F, Router
from aiogram.types import CallbackQuery, Message

from ..text import messages as M
from ..core.models import Job, new_job_id
from ..processors.subtitles import is_subtitle, parse_offset
from ..processors.trim import parse_trim
from ..text.urls import extract_urls
from .parsing import audio_source, media_target_error, parse_media_command
from .routes_links import enqueue_links
from .audio_button import NOT_YOURS
from .autodelete import keep, tidy
from .state import AppState
from .status import queued_text

router = Router(name="media")
SUBS_MAX_BYTES = 5_000_000   # a subtitle file is tiny; anything bigger isn't one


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
    reply = message.reply_to_message
    if cmd == "audio":
        reply_text = (reply.text or reply.caption) if reply else None
        reply_ents = ((reply.entities or reply.caption_entities) or []) if reply else []
        reply_urls = extract_urls(reply_text, [e.url for e in reply_ents if e.type == "text_link" and e.url]) \
            if reply_text else []
        use = audio_source(extract_urls(args, []), own_video=video_of(message) is not None,
                           reply_video=video_of(reply) is not None, reply_urls=reply_urls)
        if use in ("links", "reply_links"):
            await enqueue_links(message, app, extract_urls(args, []) if use == "links" else reply_urls, audio=True)
            return
    if cmd == "subs":   # 💬 a subtitle file (this message) burned into a video (the one it replies to)
        await _subs(message, app, args, reply)
        return
    vid = video_of(message) or video_of(reply)
    if vid is None and app.pairer is not None:
        recent = app.pairer.claim_video(message.chat.id)       # they sent the video first, then the command
        if recent is not None:
            vid = recent[:2]
        else:                                                  # a forward: its video is right behind this
            pending = app.pairer.offer_command(message.chat.id, cmd, args)
            if await app.pairer.wait(pending):
                return                                         # the video picked the command up
    if vid is None:
        await message.reply(M.AUDIO_USAGE if cmd == "audio" else media_target_error(False))
        return
    own = reply if (video_of(message) is None and video_of(reply) is not None and reply.from_user is not None
                    and not reply.from_user.is_bot) else None   # a reply to a video they uploaded: it goes too
    await queue_edit(message, app, cmd, args, vid, source_message_id=own.message_id if own else None)


def _lone_video(m: Message) -> bool:
    """A video with no command and no link in its caption (a forward, or one sent before typing a command)."""
    if video_of(m) is None or _has_media_command(m):
        return False
    return not extract_urls(m.caption, [e.url for e in (m.caption_entities or []) if e.type == "text_link" and e.url])


@router.message(_lone_video)
async def lone_video(message: Message, app: AppState) -> None:
    pending = app.pairer.claim_command(message.chat.id) if app.pairer is not None else None
    if pending is not None:   # forwarded with /trim etc. as the comment
        await queue_edit(message, app, pending.cmd, pending.args, video_of(message))
        return
    if app.pairer is not None:   # maybe they type the command next
        file_id, size = video_of(message)
        app.pairer.offer_video(message.chat.id, file_id, size, message.message_id)
    tidy()
    await message.reply(M.NO_LINK)


def subtitle_of(m: Message | None):
    d = m.document if m is not None else None
    if d and is_subtitle(Path(d.file_name or "")) and (d.file_size or 0) < SUBS_MAX_BYTES:
        return d
    return None


async def _subs(message: Message, app: AppState, args: str, reply: Message | None) -> None:
    doc, vid = subtitle_of(message), video_of(reply)
    if doc is None or vid is None:
        tidy()
        await message.reply(M.SUBS_USAGE)
        return
    try:
        offset = parse_offset(args)
    except ValueError as e:
        tidy()
        await message.reply(f"💬 {e}")
        return
    style = await app.prefs.sub_style(message.from_user.id) if app.prefs is not None else "burn"
    await queue_edit(message, app, "subs", args, vid, extra={
        "subs_file_id": doc.file_id, "subs_ext": Path(doc.file_name).suffix.lower(), "offset": offset,
        "sub_style": style, "video_name": Path(doc.file_name).stem,
        "base_caption": (reply.html_text or "") if reply is not None and reply.caption else ""})


async def queue_edit(message: Message, app: AppState, cmd: str, args: str, vid: tuple[str, int | None],
                     source_message_id: int | None = None, extra: dict | None = None) -> None:
    """Queue /trim, /convert or /audio on a video (the status message replies to `message`)."""
    file_id, size = vid
    limit = app.settings.max_download_bytes
    if size and size > limit:
        tidy()
        await message.reply(M.EDIT_TOO_BIG.format(limit=round(limit / 1e6)))
        return
    payload: dict = {"file_id": file_id, "file_size": size}
    if source_message_id:
        payload["source_message_id"] = source_message_id
    payload.update(extra or {})
    if cmd == "trim":
        try:
            spec = parse_trim(args)
        except ValueError as e:
            tidy()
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


@router.callback_query(F.data.startswith("au:"))
async def just_the_audio(cb: CallbackQuery, app: AppState) -> None:
    """🎧 Just the audio under a YouTube video: the MP3 of that same video."""
    if app.audio is None:
        await cb.answer()
        return
    reply = await app.audio.tap(cb.data, cb.from_user.id)
    await cb.answer(reply)
    if reply != NOT_YOURS and app.buttons is not None:   # used once: the button goes
        await app.buttons.tapped(cb.message, cb.data)
