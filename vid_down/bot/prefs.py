"""Personal settings (/settings): stored per user in the database, shown as on/off buttons."""
from __future__ import annotations

from ..text import messages as M

DEFAULTS = {"tiktok_music": False, "delete_link": True, "spoiler": False, "milestones": True}
LABELS = {"tiktok_music": "PREF_TIKTOK_MUSIC", "delete_link": "PREF_DELETE_LINK", "spoiler": "PREF_SPOILER", "milestones": "PREF_MILESTONES"}   # message names


class Prefs:
    def __init__(self, db):
        self.db = db

    async def get(self, user_id: int, key: str) -> bool:
        value = await self.db.pref_get(user_id, key)
        return DEFAULTS[key] if value is None else value == "1"

    async def all(self, user_id: int) -> dict[str, bool]:
        return {k: await self.get(user_id, k) for k in DEFAULTS}

    async def persona(self, user_id: int) -> str:
        value = await self.db.pref_get(user_id, "persona")
        return value if value in M.PERSONAS else M.DEFAULT

    async def next_persona(self, user_id: int) -> str:
        order = M.ORDER
        new = order[(order.index(await self.persona(user_id)) + 1) % len(order)]
        await self.db.pref_set(user_id, "persona", new)
        return new

    async def toggle(self, user_id: int, key: str) -> bool:
        new = not await self.get(user_id, key)
        await self.db.pref_set(user_id, key, "1" if new else "0")
        return new


def settings_view(values: dict[str, bool], persona: str = M.DEFAULT,
                  ig_budget: int | None = None) -> tuple[str, list[list[tuple[str, str]]]]:
    rows = [[(("✅ " if values.get(k, DEFAULTS[k]) else "⬜ ") + getattr(M, LABELS[k]), f"pref:{k}")] for k in DEFAULTS]
    rows.append([(M.PERSONA_BUTTON.format(name=M.PERSONA_NAMES.get(persona, persona)), "persona:next")])
    if ig_budget is not None:   # the boss only: how many Instagram downloads a day
        rows.append([("➖ 5", "igb:-5"), (f"📸 Insta: {ig_budget} a day", "noop"), ("➕ 5", "igb:+5")])
    return M.SETTINGS_TITLE, rows
