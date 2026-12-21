"""📋 Discord mod logs and per-server settings (no discord.py here).
The public log says what happened and why, never who did it. The private log adds the moderator and details."""
from __future__ import annotations

import json
from dataclasses import dataclass

from .giveaways import safe

SETTINGS_KEY = "discord_settings"


@dataclass
class Action:
    kind: str                    # corner release kick ban timeout untimeout warn scam purge
    target_id: int
    reason: str | None = None
    mod_id: int | None = None    # None: Pochi did it on her own
    until: float | None = None
    count: int | None = None
    extra: str | None = None     # private log only


def _why(a: Action) -> str:
    return f" **Reason:** {safe(' '.join(a.reason.split())[:300])}" if a.reason else ""


def public_text(a: Action) -> str | None:
    who = f"<@{a.target_id}>"
    lines = {
        "corner": f"🦆 {who} went to the corner.{_why(a)}",
        "release": f"🔓 {who} is out of the corner.",
        "kick": f"👢 {who} was kicked.{_why(a)}",
        "ban": f"🔨 {who} was banned.{_why(a)}",
        "timeout": f"⏳ {who} is timed out until <t:{int(a.until or 0)}:f>.{_why(a)}",
        "untimeout": f"⏳ {who}'s timeout was lifted.",
        "warn": f"⚠️ {who} was warned (warning {a.count}).{_why(a)}",
        "scam": f"🛡️ {who} went to the corner: their account seems compromised (scam links deleted).",
    }
    return lines.get(a.kind)


def private_text(a: Action) -> str:
    base = public_text(a)
    if base is None:
        base = {"purge": f"🧹 Deleted {a.count} message(s) from <@{a.target_id}>."}.get(
            a.kind, f"📋 {a.kind}: <@{a.target_id}>{_why(a)}")
    by = f"by <@{a.mod_id}>" if a.mod_id is not None else "automatic"
    text = f"{base}\n-# {by}"
    if a.extra:
        text += f" · {a.extra}"
    return text


def defang(domain: str) -> str:
    """A scam site's name that can't be clicked."""
    return domain.replace(".", "[.]")


class SettingsStore:
    """Small per-server settings: log channels, welcome channel, and so on (only IDs)."""

    def __init__(self, db):
        self.db = db

    async def _all(self) -> dict:
        try:
            return json.loads(await self.db.kv_get(SETTINGS_KEY) or "{}")
        except ValueError:
            return {}

    async def get(self, guild_id: int) -> dict:
        return dict((await self._all()).get(str(guild_id)) or {})

    async def set(self, guild_id: int, key: str, value) -> None:
        data = await self._all()
        mine = data.setdefault(str(guild_id), {})
        if value is None:
            mine.pop(key, None)
        else:
            mine[key] = value
        await self.db.kv_set(SETTINGS_KEY, json.dumps(data))
