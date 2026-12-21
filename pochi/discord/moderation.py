"""🛠️ Discord moderation helpers (no discord.py here): timeout lengths, who can't be acted on, warnings, DMs."""
from __future__ import annotations

import json

from .giveaways import parse_duration, safe

WARN_KEY = "discord_warnings"
WARNINGS_FOR_CORNER = 3      # every 3rd warning sends them to the corner
MAX_TIMEOUT_S = 28 * 86400   # Discord's limit


def timeout_seconds(text: str) -> int | None:
    seconds = parse_duration(text)
    return seconds if seconds is not None and seconds <= MAX_TIMEOUT_S else None


def why_not_act(*, is_self: bool, is_bot: bool, is_admin: bool, above_me: bool) -> str | None:
    if is_self:
        return "You can't do that to yourself."
    if is_bot:
        return "Not on bots."
    if is_admin:
        return "Not on admins."
    if above_me:
        return "Their role is above mine, so I can't. Move my role higher first."
    return None


def dm_text(kind: str, server: str, reason: str, *, until: float | None = None, count: int | None = None) -> str:
    """The note the person gets in their DMs: what happened and why, never who did it."""
    why = safe(" ".join(reason.split())[:300])
    name = safe(server)
    if kind == "kick":
        return f"👢 You were kicked from **{name}**.\nReason: {why}"
    if kind == "ban":
        return f"🔨 You were banned from **{name}**.\nReason: {why}"
    if kind == "timeout":
        return f"⏳ You're timed out in **{name}** until <t:{int(until or 0)}:f>.\nReason: {why}"
    return f"⚠️ Warning {count} in **{name}**.\nReason: {why}\nAt {WARNINGS_FOR_CORNER} warnings you go to the corner."


class WarnStore:
    def __init__(self, db):
        self.db = db

    async def _all(self) -> dict:
        try:
            return json.loads(await self.db.kv_get(WARN_KEY) or "{}")
        except ValueError:
            return {}

    async def add(self, guild_id: int, user_id: int, reason: str, *, mod_id: int, when: float) -> int:
        data = await self._all()
        items = data.setdefault(str(guild_id), {}).setdefault(str(user_id), [])
        items.append({"reason": " ".join(reason.split())[:300], "mod": mod_id, "when": when})
        await self.db.kv_set(WARN_KEY, json.dumps(data))
        return len(items)

    async def list(self, guild_id: int, user_id: int) -> list[dict]:
        return list((await self._all()).get(str(guild_id), {}).get(str(user_id), []))

    async def clear(self, guild_id: int, user_id: int) -> None:
        data = await self._all()
        data.get(str(guild_id), {}).pop(str(user_id), None)
        await self.db.kv_set(WARN_KEY, json.dumps(data))
