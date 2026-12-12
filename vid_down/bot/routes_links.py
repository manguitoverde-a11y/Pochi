"""/live <link> records a stream; any other message with links → one job per link."""
from __future__ import annotations

import time

from aiogram import Router
from aiogram.filters import Command, CommandObject
from aiogram.types import Message

from ..core.models import Job, new_job_id
from ..text import messages as M
from ..text.urls import extract_urls
from .autodelete import keep, tidy
from .parsing import command_name, parse_live
from .state import AppState
from .status import queued_text

router = Router(name="links")


@router.message(Command("live"))
async def live(message: Message, app: AppState, command: CommandObject) -> None:
    try:
        url, seconds = parse_live(command.args or "")
    except ValueError as e:
        await message.reply(str(e))
        return
    job = Job(id=new_job_id(), user_id=message.from_user.id, chat_id=message.chat.id,
              message_id=message.message_id, kind="live", payload={"url": url, "seconds": seconds}, site="live")
    queued, running = await app.queue.counts()
    status = await message.reply(queued_text(queued + running + 1, None))
    job.status_message_id = status.message_id
    await app.queue.enqueue(job)
    keep()   # the status message and the link stay until the download is done
    await app.db.user_seen(job.user_id, time.time(), request=True)


@router.message()   # must stay last: it answers everything
async def links(message: Message, app: AppState) -> None:
    text = message.text if message.text is not None else message.caption
    entities = (message.entities if message.text is not None else message.caption_entities) or []
    urls = extract_urls(text, [e.url for e in entities if e.type == "text_link" and e.url])
    if not urls:   # a stray command or chat: nudge, then both are tidied away
        cmd = command_name(text)
        tidy()
        await message.reply(M.UNKNOWN_COMMAND.format(cmd=f"/{cmd}") if cmd else M.NO_LINK)
        return
    await enqueue_links(message, app, urls)


async def enqueue_links(message: Message, app: AppState, urls: list[str], audio: bool = False) -> None:
    """One job per link (audio=True: /audio, just the sound)."""
    for url in urls:
        source = app.source_router.route(url)
        payload = {"url": url, "audio": True} if audio else {"url": url}
        job = Job(id=new_job_id(), user_id=message.from_user.id, chat_id=message.chat.id,
                  message_id=message.message_id, kind="link", payload=payload, site=source.name)
        queued, running = await app.queue.counts()
        wait = None
        if source.name == "instagram":   # Instagram's rest + a pacing gap per Instagram link ahead
            wait = await app.ig_guard.estimated_wait(ahead=await app.queue.waiting_for_site("instagram"))
        status = await message.reply(queued_text(queued + running + 1, wait))
        job.status_message_id = status.message_id
        await app.queue.enqueue(job)
        keep()
        await app.db.user_seen(job.user_id, time.time(), request=True)
