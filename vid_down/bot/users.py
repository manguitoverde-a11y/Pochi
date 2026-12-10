"""Who may use the bot: the admin, the IDs in the config file, and people the admin adds from Telegram
(by sharing a contact or with /adduser's picker). Kept aiogram-free so it can be tested."""
from __future__ import annotations

import logging
import time

from ..config import Settings
from ..delivery.telegram import PermanentSendError, TransientSendError

log = logging.getLogger(__name__)

from ..text import messages as M


class AccessList:
    def __init__(self, settings: Settings, db):
        self.settings, self.db = settings, db
        self.added: dict[int, str] = {}   # user_id -> name, from the database

    async def load(self) -> None:
        self.added = {r["user_id"]: r["name"] or str(r["user_id"]) for r in await self.db.allowed_list()}

    def from_config(self, user_id: int) -> bool:
        return user_id == self.settings.admin_id or user_id in self.settings.allowed_user_ids

    def is_allowed(self, user_id: int | None) -> bool:
        return user_id is not None and (self.from_config(user_id) or user_id in self.added)

    async def add(self, user_id: int, name: str, added_by: int) -> None:
        await self.db.allowed_add(user_id, name, added_by, time.time())
        self.added[user_id] = name

    async def remove(self, user_id: int) -> bool:
        self.added.pop(user_id, None)
        return await self.db.allowed_remove(user_id)


async def add_user(access: AccessList, api, admin_id: int, user_id: int, name: str, prefs=None) -> str:
    """Allow someone and welcome them. Returns the reply for the admin."""
    name = name.strip() or str(user_id)
    if access.is_allowed(user_id):
        return f"{name} can already use the bot."
    await access.add(user_id, name, admin_id)
    log.info("Admin allowed user %s", user_id)
    try:
        persona = await prefs.persona(user_id) if prefs is not None else M.DEFAULT
        with M.speaking(persona):   # their personality, not the admin's
            welcome = M.WELCOME
        await api.send_text(user_id, welcome)
    except (PermanentSendError, TransientSendError):
        return (f"✅ {name} can now use the bot. I couldn't message them yet: Telegram only lets bots write "
                f"to people who opened the bot first. Ask them to open it and press Start.")
    return f"✅ {name} can now use the bot. I sent them a welcome message."


async def remove_user(access: AccessList, user_id: int, name: str) -> str:
    name = name.strip() or str(user_id)
    if user_id == access.settings.admin_id:
        return "You're the admin; you can't remove yourself."
    if user_id in access.settings.allowed_user_ids:
        return (f"{name} is in the config file (VID_DOWN_ALLOWED_USER_IDS). Remove them there "
                f"and restart the bot.")
    if not await access.remove(user_id):
        return f"{name} wasn't on the list."
    log.info("Admin removed user %s", user_id)
    return f"🚫 {name} can no longer use the bot."


def format_users(access: AccessList) -> str:
    lines = ["👥 Allowed users", "", f"Admin: {access.settings.admin_id}"]
    for uid in sorted(access.settings.allowed_user_ids - {access.settings.admin_id}):
        lines.append(f"• {uid} (from the config file)")
    for uid, name in access.added.items():
        lines.append(f"• {name} ({uid})")
    if len(lines) == 3:
        lines.append("No one else yet. Share a contact with me or use /adduser.")
    return "\n".join(lines)
