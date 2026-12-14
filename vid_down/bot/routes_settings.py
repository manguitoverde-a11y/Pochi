"""/settings (personal on/off options), the Share button, and /channel (admin)."""
from __future__ import annotations

import logging

from aiogram import Bot, F, Router
from aiogram.filters import Command
from aiogram.types import CallbackQuery, ChatMemberUpdated, Message

from ..delivery.aiogram_api import keyboard
from ..delivery.telegram import PermanentSendError, TransientSendError
from ..text import messages as M
from .access import is_admin
from .prefs import DEFAULTS, SAVED, boss_view, settings_view
from .state import AppState

log = logging.getLogger(__name__)
router = Router(name="settings")


async def _view(app: AppState, uid: int, persona: str | None = None):
    """The /settings menu for this person; the boss also gets the Instagram daily limit."""
    return settings_view(await app.prefs.all(uid), persona or await app.prefs.persona(uid),
                         is_boss=is_admin(uid, app.settings), daily=await app.prefs.daily())


async def _boss_view(app: AppState):
    return boss_view(await app.ig_guard.daily_budget(), (await app.ig_guard.status()).used_today,
                     daily=await app.prefs.daily(), ai=app.ai.state if app.ai else "off",
                     big=app.big.state if app.big else "off",
                     ai_summary=await app.ai.dashboard() if app.ai else "",
                     ai_model=app.ai.engine.model if app.ai else "")


@router.message(Command("settings"))
async def settings_cmd(message: Message, app: AppState) -> None:
    text, rows = await _view(app, message.from_user.id)
    await message.answer(text, reply_markup=keyboard(rows))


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


@router.callback_query(F.data == "daily:toggle")
async def daily_toggle(cb: CallbackQuery, app: AppState) -> None:
    """🎲 Daily personality on/off (boss only)."""
    if not is_admin(cb.from_user.id, app.settings):
        await cb.answer()
        return
    on = not await app.prefs.daily()
    await app.prefs.set_daily(on)
    text, rows = await _boss_view(app)
    await cb.message.edit_text(text, reply_markup=keyboard(rows))
    await cb.answer(f"🎲 Daily personality {'on' if on else 'off'}"
                    + (f" (today: {M.PERSONA_NAMES[await app.prefs.today()]})" if on else ""))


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
