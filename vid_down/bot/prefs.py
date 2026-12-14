"""Personal settings (/settings): stored per user in the database, shown as on/off buttons."""
from __future__ import annotations

import asyncio
import random
import time

from ..text import messages as M

DEFAULTS = {"tiktok_music": False, "delete_link": True, "spoiler": False, "milestones": True}
# The settings menu is plain for everyone: personalities are for downloads.
LABELS = {"tiktok_music": "🎵 TikTok music", "delete_link": "🧹 Delete my link", "spoiler": "🙈 Spoiler blur",
          "milestones": "🎉 Milestones"}
TITLE = "⚙️ Your settings"
HINT = "Tap a switch to turn it on 🟢 or off ⚪."
GUIDE = ("🎵 Music on TikTok photo posts\n"
         "🧹 Delete your link or command after delivery\n"
         "🙈 Blur photos and videos until tapped\n"
         "🎉 A note at your 10th, 50th, 100th…\n"
         "🎭 How Pochi talks during downloads")
PERSONA_BUTTON = "🎭 Talks like: {name}"
SAVED = "Saved."


ROTATION = ("pochi", "robot", "alien")   # 🎲 Daily personality picks from these (never Normal)


class Prefs:
    def __init__(self, db, clock=time.time):
        self.db = db
        self.clock = clock
        self._lock = asyncio.Lock()

    async def get(self, user_id: int, key: str) -> bool:
        value = await self.db.pref_get(user_id, key)
        return DEFAULTS[key] if value is None else value == "1"

    async def all(self, user_id: int) -> dict[str, bool]:
        return {k: await self.get(user_id, k) for k in DEFAULTS}

    async def chosen(self, user_id: int) -> str:
        """What they picked in /settings (ignoring the daily rotation)."""
        value = await self.db.pref_get(user_id, "persona")
        return value if value in M.PERSONAS else M.DEFAULT

    async def persona(self, user_id: int) -> str:
        """Who talks to them now: their pick, or today's one while 🎲 Daily is on (Normal stays Normal)."""
        mine = await self.chosen(user_id)
        if mine != "normal" and await self.daily():
            return await self.today()
        return mine

    async def next_persona(self, user_id: int) -> str:
        """The 🎭 button: cycles all four, or while 🎲 Daily is on just switches daily ⇄ Normal."""
        if await self.daily():
            new = "pochi" if await self.chosen(user_id) == "normal" else "normal"
        else:
            order = M.ORDER
            new = order[(order.index(await self.chosen(user_id)) + 1) % len(order)]
        await self.db.pref_set(user_id, "persona", new)
        return await self.persona(user_id)

    async def daily(self) -> bool:
        return await self.db.kv_get("daily_persona") == "1"

    async def set_daily(self, on: bool) -> None:
        await self.db.kv_set("daily_persona", "1" if on else "0")

    async def today(self) -> str:
        """Today's personality for everyone. Changes at local midnight. Goes through the three in a shuffled
        order, each once every 3 days, never the same two days in a row. Kept in the database (survives restarts)."""
        day = time.strftime("%Y-%m-%d", time.localtime(self.clock()))
        async with self._lock:
            saved = (await self.db.kv_get("daily_pick") or "").split("|")
            if len(saved) == 3 and saved[0] == day and saved[1] in ROTATION:
                return saved[1]
            last = saved[1] if len(saved) == 3 else None
            bag = [x for x in (saved[2].split(",") if len(saved) == 3 else []) if x in ROTATION]
            if not bag:
                bag = random.sample(ROTATION, len(ROTATION))
                if bag[0] == last:
                    bag.reverse()
            pick, rest = bag[0], bag[1:]
            await self.db.kv_set("daily_pick", f"{day}|{pick}|{','.join(rest)}")
            return pick

    async def toggle(self, user_id: int, key: str) -> bool:
        new = not await self.get(user_id, key)
        await self.db.pref_set(user_id, key, "1" if new else "0")
        return new


ON, OFF = "🟢", "⚪"


def settings_view(values: dict[str, bool], persona: str = M.DEFAULT, is_boss: bool = False,
                  daily: bool = False) -> tuple[str, list[list[tuple[str, str]]]]:
    """One switch per row (name + 🟢 on / ⚪ off), what each one does spelled out above, then the
    personality. The boss also gets a button to their own page."""
    rows = [[(f"{LABELS[k]}  {ON if values.get(k, DEFAULTS[k]) else OFF}", f"pref:{k}")]
            for k in DEFAULTS]
    name = M.PERSONA_NAMES.get(persona, persona)
    label = f"🎲 Today: {name}" if daily and persona != "normal" else PERSONA_BUTTON.format(name=name)
    rows.append([(label, "persona:next")])
    if is_boss:
        rows.append([("👑 Boss settings ›", "boss:open")])
    return f"{TITLE}\n{HINT}\n\n{GUIDE}", rows


AI_MARK = {"on": ON, "downloading": "⏳"}


def boss_view(budget: int, used: int, daily: bool = False, ai: str = "off", ai_summary: str = "",
              ai_model: str = "") -> tuple[str, list[list[tuple[str, str]]]]:
    """The boss's page (plain words, no persona)."""
    text = (f"👑 Boss settings\n\n📸 Instagram used today: {used} / {budget}\nChange the daily limit with ➖ / ➕.\n\n"
            "🎲 Daily personality: everyone gets the same one each day (Pochi, Pochi-Bot or Alien Pochi). "
            "People who picked Normal keep Normal."
            + (f"\n\n{ai_summary}" if ai_summary else ""))
    return text, [[("➖ 5", "igb:-5"), (f"📸 {budget}/day", "noop"), ("➕ 5", "igb:+5")],
                  [(f"🎲 Daily personality  {ON if daily else OFF}", "daily:toggle")],
                  [(f"🧠 AI (experimental)  {AI_MARK.get(ai, OFF)}", "ai:toggle")]
                  + ([(f"🔄 Model: {ai_model}", "ai:model")] if ai_model else []),
                  [("‹ Back", "boss:back")]]
