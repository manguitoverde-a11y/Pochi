"""Personal settings (/settings): stored per user in the database, shown as on/off buttons."""
from __future__ import annotations

from ..text import messages as M

DEFAULTS = {"tiktok_music": False, "delete_link": True}
LABELS = {"tiktok_music": M.PREF_TIKTOK_MUSIC, "delete_link": M.PREF_DELETE_LINK}


class Prefs:
    def __init__(self, db):
        self.db = db

    async def get(self, user_id: int, key: str) -> bool:
        value = await self.db.pref_get(user_id, key)
        return DEFAULTS[key] if value is None else value == "1"

    async def all(self, user_id: int) -> dict[str, bool]:
        return {k: await self.get(user_id, k) for k in DEFAULTS}

    async def toggle(self, user_id: int, key: str) -> bool:
        new = not await self.get(user_id, key)
        await self.db.pref_set(user_id, key, "1" if new else "0")
        return new


def settings_view(values: dict[str, bool]) -> tuple[str, list[list[tuple[str, str]]]]:
    rows = [[(("✅ " if values[k] else "⬜ ") + LABELS[k], f"pref:{k}")] for k in DEFAULTS]
    return M.SETTINGS_TITLE, rows
