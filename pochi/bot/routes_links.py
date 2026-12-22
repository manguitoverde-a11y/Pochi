"""/live <link> records a stream; any other message with links → one job per link."""
from __future__ import annotations

import contextlib
import logging
import time

from aiogram import F, Router
from aiogram.filters import Command, CommandObject
from aiogram.types import CallbackQuery, Message

from ..core.models import Job, new_job_id
from ..text import messages as M
from ..text.urls import extract_urls
from ..seedr import find_magnets
from . import faq
from .access import is_admin
from .autodelete import keep, tidy
from .mood import moment_for
from .parsing import LIVE_BIG_MAX_S, LIVE_MAX_S, command_name, parse_live
from .state import AppState
from .status import queued_text

log = logging.getLogger(__name__)
router = Router(name="links")


async def _moment(app: AppState, message: Message, url: str, repeated: bool = False) -> str | None:
    """💕 Now and then, one extra line about the moment (Pochi only; never in the way of a download)."""
    try:
        return await moment_for(app.db, app.prefs, user_id=message.from_user.id,
                                name=message.from_user.first_name, url=url,
                                is_boss=is_admin(message.from_user.id, app.settings),
                                persona=M.persona_var.get(), now=time.time(), repeated=repeated)
    except Exception:
        log.exception("moment line failed")
        return None


def _with(moment: str | None, text: str) -> str:
    return f"{moment}\n{text}" if moment else text


@router.message(Command("live"))
async def live(message: Message, app: AppState, command: CommandObject) -> None:
    try:
        url, seconds = parse_live(command.args or "",
                                  max_s=LIVE_BIG_MAX_S if app.settings.big_files else LIVE_MAX_S)
    except ValueError as e:
        await message.reply(str(e))
        return
    job = Job(id=new_job_id(), user_id=message.from_user.id, chat_id=message.chat.id,
              message_id=message.message_id, kind="live", site="live",
              payload={"url": url, "seconds": seconds})
    queued, running = await app.queue.counts()
    moment = await _moment(app, message, url)
    if moment:   # 💕 stays on top of every step, not just this first message
        job.payload["moment"] = moment
    status = await message.reply(_with(moment, queued_text(queued + running + 1, None)))
    job.status_message_id = status.message_id
    await app.queue.enqueue(job)
    keep()   # the status message and the link stay until the download is done
    await app.db.user_seen(job.user_id, time.time(), request=True)


@router.message(Command("livestop"))
async def livestop(message: Message, app: AppState) -> None:
    """End your /live recording now and get what was recorded so far."""
    uid = message.from_user.id
    stopped = app.live_stops is not None and app.live_stops.stop_for(uid, boss=is_admin(uid, app.settings))
    await message.reply(M.STOPPING if stopped else M.NO_RECORDING)


@router.callback_query(F.data.startswith("livestop:"))
async def livestop_button(cb: CallbackQuery, app: AppState) -> None:
    """⏹ Stop and send, under a recording."""
    uid = cb.from_user.id
    job_id = cb.data.split(":", 1)[1]
    stopped = app.live_stops is not None and app.live_stops.stop(job_id, by=uid, boss=is_admin(uid, app.settings))
    await cb.answer(M.STOPPING if stopped else M.NO_RECORDING)


@router.callback_query(F.data.startswith("blur:"))
async def blur_button(cb: CallbackQuery, app: AppState) -> None:
    """🕵️‍♀️ Blur (or unblur) the download this button sits under."""
    chat_id = cb.message.chat.id if cb.message else cb.from_user.id
    state = await app.blur.toggle(cb.data.split(":", 1)[1], chat_id) if app.blur is not None else None
    await cb.answer(M.BLUR_TOO_LATE if state is None else (M.BLURRED if state else M.UNBLURRED))


@router.callback_query(F.data == "wa:info")
async def whatsapp_info(cb: CallbackQuery, app: AppState) -> None:
    """📱 WhatsApp? under a big video: how to share it there (a pop-up, nothing added to the chat). Once read, it goes."""
    await cb.answer(M.WHATSAPP_INFO, show_alert=True)
    if app.buttons is not None:
        await app.buttons.tapped(cb.message, cb.data)


@router.message()   # must stay last: it answers everything
async def links(message: Message, app: AppState) -> None:
    text = message.text if message.text is not None else message.caption
    entities = (message.entities if message.text is not None else message.caption_entities) or []
    magnets = find_magnets(text)
    if magnets:   # 🏴‍☠️ torrents go to Seedr (boss only), never through the home connection
        boss = is_admin(message.from_user.id, app.settings)
        if app.torrents is None or not await app.torrents.allowed(message.from_user.id, boss):
            tidy()
            await message.reply(M.NO_LINK)
            return
        keep()
        for i, magnet in enumerate(magnets):
            note = await _moment(app, message, magnet) if i == 0 else None
            await app.torrents.add(magnet, message.chat.id, message.from_user.id, message.message_id, is_boss=boss,
                                   note=note)
        return
    urls = extract_urls(text, [e.url for e in entities if e.type == "text_link" and e.url])
    if not urls:   # a stray command or chat: nudge, then both are tidied away
        cmd = command_name(text)
        tidy()
        if cmd:
            await message.reply(M.UNKNOWN_COMMAND.format(cmd=f"/{cmd}"))
        elif faq.is_thanks(text or ""):   # 🥺 she gets flustered
            await message.reply(M.THANKED)
        else:   # 💬 her own customer service: written answers, always right and in character
            reply = faq.answer(text or "", M.persona_var.get(), faq.sizes_for(app.settings))
            await message.reply(reply or (M.DONT_KNOW if faq.is_question(text or "") else M.NO_LINK))
        return
    await enqueue_links(message, app, urls)


async def enqueue_links(message: Message, app: AppState, urls: list[str], audio: bool = False) -> None:
    """One job per link (audio=True: /audio, just the sound)."""
    for i, url in enumerate(urls):
        source = app.source_router.route(url)
        payload = {"url": url, "audio": True} if audio else {"url": url}
        job = Job(id=new_job_id(), user_id=message.from_user.id, chat_id=message.chat.id,
                  message_id=message.message_id, kind="link", payload=payload, site=source.name)
        queued, running = await app.queue.counts()
        wait = None
        line = getattr(app, "reddit_line", None)
        if source.name == "instagram":   # Instagram's rest + a pacing gap per Instagram link ahead
            wait = await app.ig_guard.estimated_wait(ahead=await app.queue.waiting_for_site("instagram"))
        elif source.name == "reddit" and line is not None:   # 🟧 the Reddit line: no repeats, no flooding
            verdict = await line.admit(app.queue, message.from_user.id, url, is_admin(message.from_user.id, app.settings))
            if verdict:
                await message.reply(M.ALREADY_IN_LINE if verdict == "already" else M.REDDIT_LINE_FULL)
                continue
            wait = await line.wait_s(ahead=await app.queue.waiting_for_site("reddit"))
        moment = None
        if i == 0:   # one moment per message at most
            repeated = False
            if app.settings.cache_enabled:
                with contextlib.suppress(Exception):
                    repeated = await app.db.cache_get(source.normalize(url) + ("#audio" if audio else "")) is not None
            moment = await _moment(app, message, url, repeated)
            if moment:   # 💕 stays on top of every step, not just this first message
                job.payload["moment"] = moment
        status = await message.reply(_with(moment, queued_text(queued + running + 1, wait, source.name)))
        job.status_message_id = status.message_id
        await app.queue.enqueue(job)
        keep()
        await app.db.user_seen(job.user_id, time.time(), request=True)
