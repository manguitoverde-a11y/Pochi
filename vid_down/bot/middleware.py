"""Private chats only; allowlisted users only."""
from __future__ import annotations

import logging
import time

from aiogram import BaseMiddleware
from aiogram.types import Message

from ..text.messages import PRIVATE_BOT
from .users import AccessList

log = logging.getLogger(__name__)


class AccessMiddleware(BaseMiddleware):
    def __init__(self, access: AccessList):
        self.access = access   # admin + config file + people the admin added from Telegram
        self.warned: set[int] = set()

    async def __call__(self, handler, event: Message, data):
        if event.chat.type != "private":
            return None
        uid = event.from_user.id if event.from_user else None
        if not self.access.is_allowed(uid):
            if uid is not None and uid not in self.warned:
                self.warned.add(uid)
                await event.answer(PRIVATE_BOT)
            return None
        app = data.get("app")
        if app is not None:   # "Last Interaction" in /info
            try:
                await app.db.user_seen(uid, time.time(), name=event.from_user.first_name)
            except Exception:
                log.exception("could not record user activity")
        return await handler(event, data)
