"""/start, /help, and leaving group chats."""
from __future__ import annotations

from aiogram import F, Router
from aiogram.filters import Command, CommandStart
from aiogram.types import CallbackQuery, Message

from ..delivery.aiogram_api import keyboard
from ..text import messages as M
from .access import is_admin
from .state import AppState

router = Router(name="basic")


@router.message(CommandStart())
async def start(message: Message) -> None:
    await message.answer(M.START)


@router.message(Command("help", "commands"))   # /commands: the old v1 name
async def help_(message: Message, app: AppState) -> None:
    text, rows = M.help_view(is_admin(message.from_user.id, app.settings))
    await message.answer(text, reply_markup=keyboard(rows))


@router.callback_query(F.data.startswith("help:"))
async def help_page(cb: CallbackQuery, app: AppState) -> None:
    """🗂️ A /help topic opens in place; ‹ Back goes up one step."""
    text, rows = M.help_view(is_admin(cb.from_user.id, app.settings), cb.data.split(":", 1)[1])
    await cb.answer()
    if cb.message is not None and cb.message.text != text:
        await cb.message.edit_text(text, reply_markup=keyboard(rows))
