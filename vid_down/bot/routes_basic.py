"""/start, /help, and leaving group chats."""
from __future__ import annotations

from aiogram import Router
from aiogram.filters import Command, CommandStart
from aiogram.types import Message

from ..text import messages as M

router = Router(name="basic")

HELP = M.HELP


@router.message(CommandStart())
async def start(message: Message) -> None:
    await message.answer(M.START_GREETING + HELP)


@router.message(Command("help"))
async def help_(message: Message) -> None:
    await message.answer(HELP)
