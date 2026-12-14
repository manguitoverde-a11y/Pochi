"""🚀 Big files on the Boss page (boss only): ask first, then switch. Also takes the two numbers from
my.telegram.org when the boss pastes them (that message is deleted right away). Logic: bigfiles.py."""
from __future__ import annotations

import contextlib
import logging

from aiogram import F, Router
from aiogram.types import CallbackQuery, Message

from .. import bigfiles as BF
from ..delivery.aiogram_api import keyboard
from .access import is_admin
from .autodelete import keep
from .prefs import big_confirm_off, big_confirm_on
from .state import AppState

log = logging.getLogger(__name__)
router = Router(name="big")
READ_TIME_S = 600   # the steps to get the numbers or the build tools: 10 minutes to follow them


async def _boss_page(cb: CallbackQuery, app: AppState) -> None:
    from .routes_settings import _boss_view
    text, rows = await _boss_view(app)
    with contextlib.suppress(Exception):
        await cb.message.edit_text(text, reply_markup=keyboard(rows))


async def start_big(app: AppState, chat_id: int) -> str:
    """Turn big files on, showing what's happening. The messages manage their own clean-up."""
    keep()   # these messages aren't a menu: each one is tidied when it's done (below)
    api, msg = app.api, {"id": None}

    async def later(mid: int | None, after: float | None = None) -> None:
        if mid and app.cleaner is not None:
            with contextlib.suppress(Exception):
                await app.cleaner.later(chat_id, mid, after=after)

    async def progress(pct: int) -> None:
        if msg["id"]:
            with contextlib.suppress(Exception):
                await api.edit_text(chat_id, msg["id"], BF.BUILDING.format(pct=pct, bar=BF.bar(pct)))

    async def done() -> None:
        await later(msg["id"])

    result = await app.big.turn_on(progress, done)
    if result == "keys":
        await later(await api.send_text(chat_id, BF.ASK_KEYS), READ_TIME_S)
    elif result == "tools":
        await later(await api.send_text(chat_id, BF.NEEDS_TOOLS.format(apt=BF.APT_LINE)), READ_TIME_S)
    elif result == "building":
        msg["id"] = await api.send_text(chat_id, BF.BUILDING.format(pct=0, bar=BF.bar(0)))
    elif result == "switching":
        msg["id"] = await api.send_text(chat_id, BF.SWITCHING_ON)
    return result


@router.callback_query(F.data.startswith("big:"))
async def big_button(cb: CallbackQuery, app: AppState) -> None:
    if not is_admin(cb.from_user.id, app.settings) or app.big is None:
        await cb.answer()
        return
    action, big = cb.data.split(":", 1)[1], app.big
    chat_id = cb.message.chat.id if cb.message else cb.from_user.id
    if action == "ask":                 # the 🚀 row: always ask first, so a stray tap does nothing
        if big.state in ("building", "starting"):
            await cb.answer("⏳ Still setting up, hang on…")
            return
        text, rows = big_confirm_off(await big.minutes_if_off()) if big.state == "on" else big_confirm_on()
        await cb.message.edit_text(text, reply_markup=keyboard(rows))
        await cb.answer()
    elif action == "cancel":
        await _boss_page(cb, app)
        await cb.answer("Nothing changed")
    elif action == "on":
        await cb.answer()
        await start_big(app, chat_id)
        await _boss_page(cb, app)
    elif action == "off":
        await cb.answer()
        if big.state != "on":
            await _boss_page(cb, app)
            return
        mins = await big.minutes_if_off()
        note = await app.api.send_text(chat_id, BF.SWITCHING_OFF.format(mins=mins) if mins else BF.SWITCHING_OFF_NOW)
        if app.cleaner is not None:
            with contextlib.suppress(Exception):
                await app.cleaner.later(chat_id, note)   # swept once she's back
        await big.turn_off()
    else:
        await cb.answer()


@router.message(F.text.func(lambda t: BF.parse_keys(t) is not None))
async def big_keys(message: Message, app: AppState) -> None:
    """The boss pasted 'api_id api_hash': save them privately, delete the message, carry on."""
    if not is_admin(message.from_user.id, app.settings) or app.big is None:
        return
    api_id, api_hash = BF.parse_keys(message.text)
    with contextlib.suppress(Exception):
        await message.delete()
    if app.redactor is not None:
        app.redactor.add([api_hash])
    app.big.save_keys(api_id, api_hash)
    log.info("Big files: the boss sent the api_id and api_hash (saved in the config)")
    note = await app.api.send_text(message.chat.id, BF.KEYS_SAVED)
    if app.cleaner is not None:
        with contextlib.suppress(Exception):
            await app.cleaner.later(message.chat.id, note)
    if app.big.state == "off":
        await start_big(app, message.chat.id)
