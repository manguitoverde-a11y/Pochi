"""📲 Inline mode: "@pochi <link>" in any chat (logic in bot/inline.py).

Offers the video (or posts it at once if Pochi already has it on Telegram) and just the sound. Picking a result
posts a placeholder "via @pochi" that shows her progress, then turns into the file. Only her friends can use
it; anyone else sees a 🔒 note and nothing gets posted. Needs inline mode + inline feedback on in @BotFather."""
from __future__ import annotations

import contextlib
import logging
import time

from aiogram import F, Router
from aiogram.types import (CallbackQuery, ChosenInlineResult, InlineQuery, InlineQueryResultArticle, InlineQueryResultCachedAudio,
                           InlineQueryResultCachedDocument, InlineQueryResultCachedMpeg4Gif,
                           InlineQueryResultCachedPhoto, InlineQueryResultCachedVideo, InlineQueryResultsButton,
                           InputTextMessageContent)

from ..delivery.aiogram_api import CAPTION_MODE, keyboard
from ..text import messages as M
from .inline import button_data, find_link, inline_job, parse_button
from .state import AppState
from .status import queued_text, stage_text

log = logging.getLogger(__name__)
router = Router(name="inline")


def _cached_result(rid: str, kind: str, file_id: str, caption: str):
    """Something Pochi already has on Telegram: picking it posts it right away."""
    cap = {"caption": caption, "parse_mode": CAPTION_MODE} if caption else {}
    title = M.INLINE_VIDEO_TITLE
    if kind == "video":
        return InlineQueryResultCachedVideo(id=rid, video_file_id=file_id, title=title,
                                            description=M.INLINE_CACHED_DESC, **cap)
    if kind == "photo":
        return InlineQueryResultCachedPhoto(id=rid, photo_file_id=file_id, title=title,
                                            description=M.INLINE_CACHED_DESC, **cap)
    if kind == "animation":
        return InlineQueryResultCachedMpeg4Gif(id=rid, mpeg4_file_id=file_id, title=title, **cap)
    if kind == "audio":
        return InlineQueryResultCachedAudio(id=rid, audio_file_id=file_id, **cap)
    return InlineQueryResultCachedDocument(id=rid, document_file_id=file_id, title=title,
                                           description=M.INLINE_CACHED_DESC, **cap)


def _article(rid: str, title: str, desc: str, placeholder: str) -> InlineQueryResultArticle:
    # the ⏳ button matters twice: Telegram only says which message was posted when it has a keyboard, and
    # if that report never comes (inline feedback off in @BotFather), tapping it starts the download instead
    kind, _, tok = rid.partition(":")
    return InlineQueryResultArticle(id=rid, title=title, description=desc,
                                    input_message_content=InputTextMessageContent(message_text=placeholder),
                                    reply_markup=keyboard([[("⏳", button_data(kind, tok))]]))


@router.inline_query()
async def inline_query(q: InlineQuery, app: AppState) -> None:
    uid = q.from_user.id
    if app.access is None or not app.access.is_allowed(uid):
        with M.speaking(M.DEFAULT):
            await q.answer([], cache_time=60, is_personal=True,
                           button=InlineQueryResultsButton(text=M.INLINE_PRIVATE, start_parameter="private"))
        return
    with M.speaking(await app.prefs.persona(uid)):
        url = find_link(q.query)
        if url is None:
            await q.answer([], cache_time=0, is_personal=True,
                           button=InlineQueryResultsButton(text=M.INLINE_HINT, start_parameter="inline"))
            return
        results = []
        hit = None
        if app.settings.cache_enabled:
            with contextlib.suppress(Exception):
                hit = await app.db.cache_get(app.source_router.route(url).normalize(url))
        if hit and len(hit[0]) == 1:   # one file Pochi already has: posts instantly
            f = hit[0][0]
            results.append(_cached_result(f"c:{app.inline.add(uid, url, False)}", f["kind"], f["file_id"], hit[1]))
        else:
            tok = app.inline.add(uid, url, audio=False)
            results.append(_article(f"v:{tok}", M.INLINE_VIDEO_TITLE, M.INLINE_VIDEO_DESC,
                                    stage_text("downloading", seed=tok)))
        tok = app.inline.add(uid, url, audio=True)
        results.append(_article(f"a:{tok}", M.INLINE_AUDIO_TITLE, M.INLINE_AUDIO_DESC,
                                stage_text("downloading", seed=tok)))
        await q.answer(results, cache_time=0, is_personal=True)


async def _start(app: AppState, uid: int, tok: str, inline_id: str) -> bool:
    """Start the download for a placeholder. False if that pick is gone (already started, or too old)."""
    pick = app.inline.take(tok, uid)
    if pick is None or app.access is None or not app.access.is_allowed(uid):
        return False
    url, audio = pick
    source = app.source_router.route(url)
    job = inline_job(uid, url, inline_id, audio=audio, site=source.name)
    pos = await app.queue.enqueue(job)
    log.info("Inline pick from user %s (%s)", uid, source.name)
    await app.db.user_seen(uid, time.time(), request=True)
    if pos > 1:
        with M.speaking(await app.prefs.persona(uid)), contextlib.suppress(Exception):
            await app.api.edit_inline_text(inline_id, queued_text(pos, None))
    return True


@router.chosen_inline_result()
async def inline_chosen(r: ChosenInlineResult, app: AppState) -> None:
    """They picked one: download it like any link; the placeholder shows the progress, then the file."""
    kind, _, tok = r.result_id.partition(":")
    log.info("Inline choice received (%s)", kind)
    if kind == "c" or not r.inline_message_id:   # already posted (cached), or not ours
        return
    uid = r.from_user.id
    if not await _start(app, uid, tok, r.inline_message_id):
        with M.speaking(await app.prefs.persona(uid)), contextlib.suppress(Exception):
            await app.api.edit_inline_text(r.inline_message_id, M.INLINE_EXPIRED)


@router.callback_query(F.data.startswith("inline:"))
async def inline_wait(cb: CallbackQuery, app: AppState) -> None:
    """Someone tapped ⏳ on a placeholder. Normally she's already on it; if Telegram never reported the pick
    (inline feedback off), the person who posted it can start it this way."""
    got = parse_button(cb.data)
    if got and cb.inline_message_id and await _start(app, cb.from_user.id, got[1], cb.inline_message_id):
        log.info("Inline download started from the wait button (is inline feedback on in @BotFather?)")
    await cb.answer(M.WORKING)
