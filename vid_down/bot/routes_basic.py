"""/start, /help, and leaving group chats."""
from __future__ import annotations

from aiogram import Bot, Router
from aiogram.filters import Command, CommandStart
from aiogram.types import ChatMemberUpdated, Message

from ..text import messages as M

router = Router(name="basic")

HELP = M.HELP


@router.message(CommandStart())
async def start(message: Message) -> None:
    await message.answer(M.START_GREETING + HELP)


@router.message(Command("help"))
async def help_(message: Message) -> None:
    await message.answer(HELP)


@router.my_chat_member()
async def leave_groups(event: ChatMemberUpdated, bot: Bot) -> None:
    if event.chat.type != "private" and event.new_chat_member.status in ("member", "administrator"):
        await bot.leave_chat(event.chat.id)
