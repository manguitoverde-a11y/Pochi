"""👋 Discord newcomers (no discord.py here): Pochi's welcome lines and the raid watch."""
from __future__ import annotations

import random
from collections import defaultdict, deque

from .giveaways import safe

RAID_JOINS = 10
RAID_WINDOW_S = 60

_HI = (
    "omg hi {who} 💕 welcome to **{server}**",
    "{who} just walked in ✨ welcome to **{server}** 🎀",
    "a new friend 🥺 hiii {who}, welcome to **{server}**",
    "{who} is here 😭💕 welcome welcome to **{server}**",
    "look who showed up (*´▽`*) hi {who}, welcome to **{server}**",
    "{who} 🤭 welcome to **{server}**, make yourself comfy",
)
_RULES = (" read {rules} first pls 🥺", " the rules are in {rules}, be nice ok 😌", " peek at {rules} before anything ✨")


def welcome_text(user_id: int, server: str, rules_id: int | None, rng=random) -> str:
    text = rng.choice(_HI).format(who=f"<@{user_id}>", server=safe(server))
    if rules_id:
        text += rng.choice(_RULES).format(rules=f"<#{rules_id}>")
    return text


class RaidWatch:
    """Too many joins too fast: True once, then quiet until the joins calm down again."""

    def __init__(self, limit: int = RAID_JOINS, window: float = RAID_WINDOW_S):
        self.limit, self.window = limit, window
        self._joins: dict[int, deque] = defaultdict(deque)
        self._alarm: dict[int, bool] = defaultdict(bool)

    def add(self, guild_id: int, when: float) -> bool:
        q = self._joins[guild_id]
        q.append(when)
        while q and when - q[0] > self.window:
            q.popleft()
        if len(q) == 1:
            self._alarm[guild_id] = False   # calm again: ready for the next raid
        if len(q) >= self.limit and not self._alarm[guild_id]:
            self._alarm[guild_id] = True
            return True
        return False
