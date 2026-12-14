"""Admin: add people by sharing their contact or with /adduser's picker; /removeuser; /users."""
from __future__ import annotations

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.types import (KeyboardButton, KeyboardButtonRequestUsers, Message, ReplyKeyboardMarkup,
                           ReplyKeyboardRemove)

from ..text import messages as M
from .access import is_admin
from .autodelete import tidy
from .state import AppState
from .users import add_user, format_users, remove_user

router = Router(name="users")
ADD, REMOVE = 1, 2
NO_ID = ("That contact isn't linked to a Telegram account I can see (they may not be in your phone's "
         "contacts). Use /adduser and pick them from the list instead.")


def _picker(request_id: int, label: str) -> ReplyKeyboardMarkup:
    button = KeyboardButton(text=label, request_users=KeyboardButtonRequestUsers(
        request_id=request_id, user_is_bot=False, max_quantity=1, request_name=True, request_username=True))
    return ReplyKeyboardMarkup(keyboard=[[button]], resize_keyboard=True, one_time_keyboard=True)


def _name(first: str | None, last: str | None, username: str | None, user_id: int) -> str:
    full = " ".join(p for p in (first, last) if p)
    return full or (f"@{username}" if username else str(user_id))


@router.message(F.contact)
async def shared_contact(message: Message, app: AppState) -> None:
    tidy()
    if not is_admin(message.from_user.id, app.settings):
        await message.answer(M.NO_LINK)
        return
    c = message.contact
    if not c.user_id:
        await message.answer(NO_ID)
        return
    await message.answer(await add_user(app.access, app.api, app.settings.admin_id, c.user_id,
                                        _name(c.first_name, c.last_name, None, c.user_id), prefs=app.prefs))


@router.message(Command("adduser"))
async def adduser(message: Message, app: AppState) -> None:
    if is_admin(message.from_user.id, app.settings):
        await message.answer("Who should be able to use the bot?", reply_markup=_picker(ADD, "👤 Choose who to add"))


@router.message(Command("removeuser"))
async def removeuser(message: Message, app: AppState) -> None:
    if is_admin(message.from_user.id, app.settings):
        await message.answer("Who should lose access?", reply_markup=_picker(REMOVE, "🚫 Choose who to remove"))


@router.message(F.users_shared)
async def picked(message: Message, app: AppState) -> None:
    tidy()
    if not is_admin(message.from_user.id, app.settings):
        return
    shared = message.users_shared
    users = list(getattr(shared, "users", None) or [])
    if users:
        picks = [(u.user_id, _name(u.first_name, u.last_name, u.username, u.user_id)) for u in users]
    else:   # older Bot API shape: only IDs
        picks = [(uid, str(uid)) for uid in (getattr(shared, "user_ids", None) or [])]
    for user_id, name in picks:
        if shared.request_id == ADD:
            text = await add_user(app.access, app.api, app.settings.admin_id, user_id, name, prefs=app.prefs)
        else:
            text = await remove_user(app.access, user_id, name)
        await message.answer(text, reply_markup=ReplyKeyboardRemove())


@router.message(Command("users"))
async def users_cmd(message: Message, app: AppState) -> None:
    if is_admin(message.from_user.id, app.settings):
        await message.answer(format_users(app.access))
