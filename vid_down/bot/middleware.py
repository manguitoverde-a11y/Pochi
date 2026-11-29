"""Private chats only; allowlisted users only."""
from __future__ import annotations

import logging
import time

from aiogram import BaseMiddleware
from aiogram.types import Message

from ..config import Settings
from .access import is_allowed

log = logging.getLogger(__name__)


class AccessMiddleware(BaseMiddleware):
    def __init__(self, settings: Settings):
        self.settings = settings
        self.warned: set[int] = set()

    async def __call__(self, handler, event: Message, data):
        if event.chat.type != "private":
            return None
        uid = event.from_user.id if event.from_user else None
        if not is_allowed(uid, self.settings):
            if uid is not None and uid not in self.warned:
                self.warned.add(uid)
                await event.answer("This is a private bot.")
            return None
        app = data.get("app")
        if app is not None:   # "Last Interaction" in /info
            try:
                await app.db.user_seen(uid, time.time())
            except Exception:
                log.exception("could not record user activity")
        return await handler(event, data)
