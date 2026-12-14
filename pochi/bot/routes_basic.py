"""/start, /help, and leaving group chats."""
from __future__ import annotations

from aiogram import Router
from aiogram.filters import Command, CommandStart
from aiogram.types import Message

from ..text import messages as M
from .access import is_admin
from .state import AppState

router = Router(name="basic")


@router.message(CommandStart())
async def start(message: Message) -> None:
    await message.answer(M.START)


@router.message(Command("help", "commands"))   # /commands: the old v1 name
async def help_(message: Message, app: AppState) -> None:
    await message.answer(M.help_text(is_admin(message.from_user.id, app.settings)))
