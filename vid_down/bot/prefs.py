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


ON, OFF = "🟢", "⚪"


def settings_view(values: dict[str, bool], persona: str = M.DEFAULT,
                  is_boss: bool = False) -> tuple[str, list[list[tuple[str, str]]]]:
    """One switch per row (name + 🟢 on / ⚪ off), what each one does spelled out above, then the
    personality. The boss also gets a button to their own page."""
    rows = [[(f"{getattr(M, LABELS[k])}  {ON if values.get(k, DEFAULTS[k]) else OFF}", f"pref:{k}")]
            for k in DEFAULTS]
    rows.append([(M.PERSONA_BUTTON.format(name=M.PERSONA_NAMES.get(persona, persona)), "persona:next")])
    if is_boss:
        rows.append([("👑 Boss settings ›", "boss:open")])
    return f"{M.SETTINGS_TITLE}\n{M.SETTINGS_HINT}\n\n{M.SETTINGS_GUIDE}", rows


def boss_view(budget: int, used: int) -> tuple[str, list[list[tuple[str, str]]]]:
    """The boss's page (plain words, no persona)."""
    text = f"👑 Boss settings\n\n📸 Instagram used today: {used} / {budget}\nChange the daily limit with ➖ / ➕."
    return text, [[("➖ 5", "igb:-5"), (f"📸 Insta: {budget}/day", "noop"), ("➕ 5", "igb:+5")],
                  [("‹ Back", "boss:back")]]
