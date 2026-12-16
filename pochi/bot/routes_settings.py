"""/settings (personal on/off options), the Share button, and /channel (admin)."""
from __future__ import annotations

import logging

from aiogram import Bot, F, Router
from aiogram.filters import Command
from aiogram.types import (CallbackQuery, ChatMemberUpdated, KeyboardButton, Message, ReplyKeyboardMarkup,
                           ReplyKeyboardRemove, WebAppInfo)

from ..delivery.aiogram_api import keyboard
from ..delivery.telegram import PermanentSendError, TransientSendError
from ..text import messages as M
from .access import is_admin
from . import webapp
from .autodelete import tidy
from .prefs import DEFAULTS, SAVED, big_confirm_off, big_confirm_on, boss_view, settings_view
from .state import AppState

log = logging.getLogger(__name__)
router = Router(name="settings")


async def _view(app: AppState, uid: int, persona: str | None = None):
    """The /settings menu for this person; the boss also gets the Instagram daily limit."""
    return settings_view(await app.prefs.all(uid), persona or await app.prefs.persona(uid),
                         is_boss=is_admin(uid, app.settings), spoiler=await app.prefs.spoiler_mode(uid))


async def _boss_view(app: AppState):
    return boss_view(await app.ig_guard.daily_budget(), (await app.ig_guard.status()).used_today,
                     ai=app.ai.state if app.ai else "off",
                     big=app.big.state if app.big else "off",
                     ai_summary=await app.ai.dashboard() if app.ai else "",
                     ai_model=app.ai.engine.model if app.ai else "")


@router.message(Command("settings"))
async def settings_cmd(message: Message, app: AppState) -> None:
    text, rows = await _view(app, message.from_user.id)
    await message.answer(text, reply_markup=keyboard(rows))
    if app.settings.webapp_url and message.chat.type == "private":   # ⚙️ the full settings screen too
        url = webapp.link(app.settings.webapp_url, await webapp.state_for(app.prefs, message.from_user.id),
                          await _boss_state(app) if is_admin(message.from_user.id, app.settings) else None)
        await message.answer(M.SETTINGS_APP_HINT, reply_markup=ReplyKeyboardMarkup(
            keyboard=[[KeyboardButton(text=M.SETTINGS_APP_BUTTON, web_app=WebAppInfo(url=url))]],
            resize_keyboard=True, one_time_keyboard=True))


async def _boss_state(app: AppState) -> dict:
    """The 👑 tab: what the boss sees and can change on the settings screen."""
    import asyncio
    from ..ai.perf import cpu_percent, read_cpu
    from ..core.report import cpu_temp
    before = read_cpu()
    await asyncio.sleep(0.3)
    temp = cpu_temp()
    queued, running = await app.queue.counts()
    return {"ig_budget": await app.ig_guard.daily_budget(), "ig_used": (await app.ig_guard.status()).used_today,
            "big": "on" if app.big is not None and app.big.state == "on" else "off",
            "ai": "on" if app.ai is not None and app.ai.state not in ("off", "missing") else "off",
            "model": getattr(getattr(app.ai, "engine", None), "model", "") or "",
            "temp": round(temp) if temp is not None else None, "cpu": cpu_percent(before, read_cpu()),
            "queue": queued + running}


@router.message(F.web_app_data)
async def settings_saved(message: Message, app: AppState) -> None:
    """⚙️ Save on the settings screen: their own switches, and (boss only) the 👑 part."""
    tidy()
    uid = message.from_user.id
    try:
        save = webapp.parse_save(message.web_app_data.data)
    except ValueError as e:
        log.warning("Settings screen sent something odd: %s", e)
        await message.answer(M.SETTINGS_BAD, reply_markup=ReplyKeyboardRemove())
        return
    changed = await webapp.apply_mine(app.prefs, uid, save.get("mine", {}))
    big_ask = None
    if "boss" in save and is_admin(uid, app.settings):
        boss = save["boss"]
        if "ig_budget" in boss and boss["ig_budget"] != await app.ig_guard.daily_budget():
            await app.ig_guard.set_daily_budget(boss["ig_budget"])
            changed.append("ig_budget")
        if "ai" in boss and app.ai is not None and boss["ai"] != (app.ai.state not in ("off", "missing")):
            await (app.ai.turn_on() if boss["ai"] else app.ai.turn_off())
            changed.append("ai")
        if "big" in boss and app.big is not None and boss["big"] != (app.big.state == "on") \
                and app.big.state in ("on", "off"):
            big_ask = big_confirm_on() if boss["big"] else big_confirm_off(await app.big.minutes_if_off())
    log.info("Settings screen: %s changed", ", ".join(changed) if changed else "nothing")
    with M.speaking(await app.prefs.persona(uid)):   # in the voice they just picked
        await message.answer(M.SETTINGS_SAVED if changed else M.SETTINGS_SAME, reply_markup=ReplyKeyboardRemove())
    if big_ask:   # 🚀 still asks first, with its warning, like the Boss page
        await message.answer(big_ask[0], reply_markup=keyboard(big_ask[1]))


@router.callback_query(F.data.startswith("igb:"))
async def ig_budget(cb: CallbackQuery, app: AppState) -> None:
    if not is_admin(cb.from_user.id, app.settings):
        await cb.answer()
        return
    step = int(cb.data.split(":", 1)[1])
    n = await app.ig_guard.set_daily_budget(await app.ig_guard.daily_budget() + step)
    text, rows = await _boss_view(app)
    await cb.message.edit_text(text, reply_markup=keyboard(rows))
    await cb.answer(f"Instagram: {n} downloads a day")


@router.callback_query(F.data == "ai:toggle")
async def ai_toggle(cb: CallbackQuery, app: AppState) -> None:
    """🧠 Experimental AI on/off (boss only). Off frees its RAM right away."""
    if not is_admin(cb.from_user.id, app.settings) or app.ai is None:
        await cb.answer()
        return
    if app.ai.state in ("on", "downloading"):
        await app.ai.turn_off()
        note, alert = "🧠 AI off (its RAM is free again)", False
    else:
        state = await app.ai.turn_on()
        note, alert = {"on": ("🧠 AI on", False),
                       "downloading": ("🧠 Downloading the model first (a few minutes). I'll tell you when it's ready.", True),
                       "missing": (app.ai.summary(), True)}.get(state, ("🧠 AI off", False))
    text, rows = await _boss_view(app)
    await cb.message.edit_text(text, reply_markup=keyboard(rows))
    await cb.answer(note, show_alert=alert)


@router.callback_query(F.data == "ai:model")
async def ai_model(cb: CallbackQuery, app: AppState) -> None:
    """🔄 Try the next AI model (the old one is deleted; its numbers start fresh)."""
    if not is_admin(cb.from_user.id, app.settings) or app.ai is None:
        await cb.answer()
        return
    model = await app.ai.next_model()
    text, rows = await _boss_view(app)
    await cb.message.edit_text(text, reply_markup=keyboard(rows))
    await cb.answer(f"🔄 Now using {model}" + (" (downloading it first)" if app.ai.state == "downloading" else ""))


@router.callback_query(F.data.in_({"boss:open", "boss:back"}))
async def boss_page(cb: CallbackQuery, app: AppState) -> None:
    """👑 Boss settings opens in place; ‹ Back returns to the normal settings."""
    if not is_admin(cb.from_user.id, app.settings):
        await cb.answer()
        return
    text, rows = await (_boss_view(app) if cb.data == "boss:open" else _view(app, cb.from_user.id))
    await cb.message.edit_text(text, reply_markup=keyboard(rows))
    await cb.answer()


@router.callback_query(F.data.startswith("pref:"))
async def toggle_pref(cb: CallbackQuery, app: AppState) -> None:
    key = cb.data.split(":", 1)[1]
    if key not in DEFAULTS or not app.access.is_allowed(cb.from_user.id):
        await cb.answer()
        return
    if key == "spoiler":   # 🌫️ three states: off → always → 🕵️‍♀️ per video
        await app.prefs.next_spoiler(cb.from_user.id)
    else:
        await app.prefs.toggle(cb.from_user.id, key)
    _, rows = await _view(app, cb.from_user.id)
    await cb.message.edit_reply_markup(reply_markup=keyboard(rows))
    await cb.answer(SAVED)


@router.callback_query(F.data == "persona:next")
async def next_persona(cb: CallbackQuery, app: AppState) -> None:
    uid = cb.from_user.id
    if not app.access.is_allowed(uid):
        await cb.answer()
        return
    persona = await app.prefs.next_persona(uid)
    with M.speaking(persona):   # redraw the menu in the new voice right away
        text, rows = await _view(app, uid, persona)
        await cb.message.edit_text(text, reply_markup=keyboard(rows))
        await cb.answer(SAVED)


@router.callback_query(F.data.startswith("share:"))
async def share(cb: CallbackQuery, app: AppState) -> None:
    if not app.access.is_allowed(cb.from_user.id):
        await cb.answer()
        return
    try:
        text, done = await app.sharing.share(cb.data.split(":", 1)[1], cb.from_user.id)
    except (PermanentSendError, TransientSendError) as e:
        log.warning("Sharing to the channel failed: %s", e)
        await cb.answer(M.SHARE_FAILED, show_alert=True)
        return
    await cb.answer(text)
    if done:
        ch = await app.sharing.channel()
        label = M.SHARED_BUTTON.format(channel=ch[1] if ch else "")
        if cb.message.text:   # the small prompt under an album
            await cb.message.edit_text(label)
        else:
            await cb.message.edit_reply_markup(reply_markup=keyboard([[(label, "noop")]]))


@router.callback_query(F.data == "noop")
async def noop(cb: CallbackQuery) -> None:
    await cb.answer(M.SHARE_ALREADY)


def _channel_view(ch, everyone: bool):
    if ch is None:
        return ("No channel is linked.\n\nTo link one: add me to your channel as an administrator "
                "with permission to post messages. I'll link it and tell you."), None
    who = "everyone allowed" if everyone else "only you"
    text = f"📢 Linked channel: {ch[1]}\nWho can share: {who}"
    rows = [[("Let everyone allowed share" if not everyone else "Only I can share", "chan:everyone")],
            [("Unlink this channel", "chan:unlink")]]
    return text, rows


@router.message(Command("channel"))
async def channel_cmd(message: Message, app: AppState) -> None:
    if not is_admin(message.from_user.id, app.settings):
        return
    text, rows = _channel_view(await app.sharing.channel(), await app.sharing.everyone())
    await message.answer(text, reply_markup=keyboard(rows))


@router.callback_query(F.data.startswith("chan:"))
async def channel_buttons(cb: CallbackQuery, app: AppState) -> None:
    if not is_admin(cb.from_user.id, app.settings):
        await cb.answer()
        return
    if cb.data == "chan:everyone":
        await app.sharing.set_everyone(not await app.sharing.everyone())
    elif cb.data == "chan:unlink":
        await app.sharing.unlink()
    text, rows = _channel_view(await app.sharing.channel(), await app.sharing.everyone())
    await cb.message.edit_text(text, reply_markup=keyboard(rows))
    await cb.answer("Saved")


@router.my_chat_member()
async def membership(event: ChatMemberUpdated, bot: Bot, app: AppState) -> None:
    """Channel + admin adds the bot as administrator -> link it. Anything else that isn't private -> leave."""
    chat, status = event.chat, event.new_chat_member.status
    if chat.type == "private":
        return
    if chat.type == "channel":
        if status == "administrator":
            reply = await app.sharing.link(chat.id, chat.title or "your channel", by=event.from_user.id)
            if reply:
                await app.api.send_text(app.settings.admin_id, reply)
                return
        elif status in ("left", "kicked"):
            ch = await app.sharing.channel()
            if ch and ch[0] == chat.id:
                await app.sharing.unlink()
                await app.api.send_text(app.settings.admin_id, f"📢 I was removed from \"{ch[1]}\", so it's unlinked.")
            return
    if status in ("member", "administrator"):
        await bot.leave_chat(chat.id)
