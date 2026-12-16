"""Private chats only; allowlisted users only."""
from __future__ import annotations

import contextlib
import logging
import time

from aiogram import BaseMiddleware
from aiogram.client.session.middlewares.base import BaseRequestMiddleware
from aiogram.types import CallbackQuery, Message

from ..text import messages as M
from .autodelete import finish, note_sent, tidying
from .persona import in_persona
from .users import AccessList

log = logging.getLogger(__name__)


class AccessMiddleware(BaseMiddleware):
    def __init__(self, access: AccessList, cleaner=None):
        self.access = access   # admin + config file + people the admin added from Telegram
        self.cleaner = cleaner
        self.warned: set[int] = set()

    async def __call__(self, handler, event: Message, data):
        if event.chat.type != "private":
            return None
        uid = event.from_user.id if event.from_user else None
        if not self.access.is_allowed(uid):
            ids = [event.message_id]
            if uid is not None and uid not in self.warned:
                self.warned.add(uid)
                ids.append((await event.answer(M.PRIVATE_BOT)).message_id)
            if self.cleaner is not None:   # strangers' messages and the "private bot" reply are tidied too
                with contextlib.suppress(Exception):
                    await self.cleaner.later(event.chat.id, *ids)
            return None
        app = data.get("app")
        if app is not None:   # "Last Interaction" in /info
            try:
                await app.db.user_seen(uid, time.time(), name=event.from_user.first_name)
            except Exception:
                log.exception("could not record user activity")
        return await handler(event, data)



class PersonaMiddleware(BaseMiddleware):
    """Answer each person in the personality they picked in /settings (logic in bot/persona.py)."""

    def __init__(self, prefs):
        self.prefs = prefs

    async def __call__(self, handler, event, data):
        return await in_persona(self.prefs, event, lambda: handler(event, data))


class CleanupMiddleware(BaseMiddleware):
    """Commands, their replies and menus are tidied away after a while (logic in bot/autodelete.py).
    Tapping a button on a menu gives it the full time again."""

    def __init__(self, cleaner):
        self.cleaner = cleaner

    async def __call__(self, handler, event, data):
        if isinstance(event, CallbackQuery):
            msg = event.message
            chat_id = msg.chat.id if msg is not None else event.from_user.id
            if msg is not None:
                with contextlib.suppress(Exception):
                    await self.cleaner.bump(chat_id, msg.message_id)
            with tidying(chat_id, None, tidy=True) as t:
                try:
                    return await handler(event, data)
                finally:
                    await finish(self.cleaner, t)
        text = event.text or event.caption or ""
        with tidying(event.chat.id, event.message_id, tidy=text.startswith("/")) as t:
            try:
                return await handler(event, data)
            finally:
                await finish(self.cleaner, t)


class SentMessages(BaseRequestMiddleware):
    """Tells the cleanup which text messages Pochi sent while handling a command."""

    async def __call__(self, make_request, bot, method):
        result = await make_request(bot, method)
        with contextlib.suppress(Exception):
            if type(method).__name__ == "SendMessage":
                note_sent("SendMessage", result.chat.id, result.message_id)
        return result


class ActivityMiddleware(BaseMiddleware):
    """Every message, tap or inline query tells the AI writer Pochi is in use (it waits for quiet)."""

    def __init__(self, poke):
        self.poke = poke

    async def __call__(self, handler, event, data):
        with contextlib.suppress(Exception):
            self.poke()
        return await handler(event, data)
