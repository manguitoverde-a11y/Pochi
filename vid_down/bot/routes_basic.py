"""/start, /help, and leaving group chats."""
from __future__ import annotations

from aiogram import Bot, Router
from aiogram.filters import Command, CommandStart
from aiogram.types import ChatMemberUpdated, Message

router = Router(name="basic")

HELP = (
    "Send me a link and I'll send the video or photos back.\n\n"
    "Works with YouTube, Instagram (posts, reels, stories), X, TikTok, Reddit, Facebook, Erome, "
    "4chan media and Twitch clips, plus many other sites.\n\n"
    "Videos you send:\n"
    "• /trim 0:10-0:45 — cut a part (fast; may start up to ~2 s early)\n"
    "• /trim exact 0:10-0:45 — frame-accurate cut (slower)\n"
    "• /convert — turn any video into a normal MP4\n"
    "Put the command in the video's caption, or reply to the video with it (videos up to 20 MB).\n\n"
    "Telegram lets bots send files up to 50 MB. For bigger videos I pick a smaller quality, "
    "or compress them if I have to (that can take a few minutes).\n\n"
    "/info — your stats\n"
    "/users, /adduser, /removeuser — admin: manage who can use the bot (or just share a contact)\n"
    "/status — queue and Instagram status"
)


@router.message(CommandStart())
async def start(message: Message) -> None:
    await message.answer("Hi! " + HELP)


@router.message(Command("help"))
async def help_(message: Message) -> None:
    await message.answer(HELP)


@router.my_chat_member()
async def leave_groups(event: ChatMemberUpdated, bot: Bot) -> None:
    if event.chat.type != "private" and event.new_chat_member.status in ("member", "administrator"):
        await bot.leave_chat(event.chat.id)
