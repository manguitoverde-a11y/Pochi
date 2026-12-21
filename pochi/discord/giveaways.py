"""🎉 Discord giveaways: the rules, the fair draw and the saved list. No discord.py here (the glue is client.py)."""
from __future__ import annotations

import json
import random
import re
from dataclasses import asdict, dataclass, field

DAY = 86400
MIN_S, MAX_S = 60, 30 * DAY
MAX_WINNERS = 20
PRIZE_MAX = 200
KEEP_ENDED_S = 7 * DAY   # ended ones stay a week, for rerolls
KV_KEY = "discord_giveaways"
EMOJI = "🎉"

_UNIT = {"m": 60, "h": 3600, "d": DAY, "w": 7 * DAY}
_PART = re.compile(r"(\d+)\s*([mhdw])")


def parse_duration(text: str) -> int | None:
    """'30m', '2h', '1d', '1h30m', '1w' -> seconds. None if unreadable or outside 1 minute to 30 days."""
    text = (text or "").strip().lower().replace(" ", "")
    if not text or _PART.sub("", text):
        return None
    total = sum(int(n) * _UNIT[u] for n, u in _PART.findall(text))
    return total if MIN_S <= total <= MAX_S else None


def safe(text: str) -> str:
    """A prize name as plain text: no formatting, no @everyone/@here, no mentions."""
    for ch in "\\*_~`|>[]<":
        text = text.replace(ch, "\\" + ch)
    return re.sub(r"@(everyone|here)", "@\u200b\\1", text)


@dataclass
class Giveaway:
    id: str
    guild_id: int
    channel_id: int
    message_id: int
    host_id: int
    prize: str
    winners: int
    ends_at: float
    role_id: int | None = None
    min_days: int | None = None
    status: str = "running"          # running, ended, cancelled
    winner_ids: list[int] = field(default_factory=list)

    def __post_init__(self):
        self.prize = " ".join(self.prize.split())[:PRIZE_MAX]
        self.winners = max(1, min(MAX_WINNERS, int(self.winners)))


@dataclass
class Entrant:
    id: int
    bot: bool = False
    roles: tuple[int, ...] = ()
    joined_at: float | None = 0.0    # None: no longer in the server


def pick_winners(entrants: list[Entrant], g: Giveaway, *, now: float, rng=random,
                 exclude: set[int] | None = None) -> list[int]:
    """At random among valid entries: not a bot, not the host, has the role, in the server long enough."""
    exclude = exclude or set()
    valid, seen = [], set()
    for e in entrants:
        if e.id in seen or e.bot or e.id == g.host_id or e.id in exclude or e.joined_at is None:
            continue
        if g.role_id is not None and g.role_id not in e.roles:
            continue
        if g.min_days and now - e.joined_at < g.min_days * DAY:
            continue
        seen.add(e.id)
        valid.append(e.id)
    return rng.sample(valid, min(g.winners, len(valid)))


def _plural(n: int) -> str:
    return f"{n} winner" + ("" if n == 1 else "s")


def _rules(g: Giveaway) -> str:
    parts = []
    if g.role_id is not None:
        parts.append(f"Must have <@&{g.role_id}>")
    if g.min_days:
        parts.append(f"In the server {g.min_days}+ days")
    return " · ".join(parts)


def post_text(g: Giveaway) -> str:
    lines = [f"{EMOJI} **{safe(g.prize)}**",
             f"Hosted by <@{g.host_id}> · {_plural(g.winners)} · ends <t:{int(g.ends_at)}:R>",
             f"React with {EMOJI} to join"]
    if _rules(g):
        lines.append(_rules(g))
    return "\n".join(lines)


def ended_text(g: Giveaway, winner_ids: list[int]) -> str:
    who = ", ".join(f"<@{w}>" for w in winner_ids) or "no valid entries"
    return (f"{EMOJI} **{safe(g.prize)}**\nHosted by <@{g.host_id}> · Ended <t:{int(g.ends_at)}:R>\n"
            f"Winner{'s' if len(winner_ids) > 1 else ''}: {who}")


def cancelled_text(g: Giveaway) -> str:
    return f"~~{EMOJI} {safe(g.prize)}~~\nCancelled by the host <@{g.host_id}>"


def announce_text(g: Giveaway, winner_ids: list[int]) -> str:
    if not winner_ids:
        return f"😢 No valid entries for **{safe(g.prize)}**. Hosted by <@{g.host_id}>"
    who = ", ".join(f"<@{w}>" for w in winner_ids)
    return f"{EMOJI} {who} won **{safe(g.prize)}**! Hosted by <@{g.host_id}>"


class GiveawayStore:
    """Saved in Pochi's database, so a restart or /update never loses or redraws one."""

    def __init__(self, db):
        self.db = db

    async def _all(self) -> dict[str, Giveaway]:
        try:
            raw = json.loads(await self.db.kv_get(KV_KEY) or "{}")
        except ValueError:
            return {}
        out = {}
        for key, data in raw.items():
            try:
                out[key] = Giveaway(**data)
            except TypeError:
                continue
        return out

    async def _write(self, items: dict[str, Giveaway]) -> None:
        await self.db.kv_set(KV_KEY, json.dumps({k: asdict(v) for k, v in items.items()}))

    async def save(self, g: Giveaway) -> None:
        items = await self._all()
        items[g.id] = g
        await self._write(items)

    async def get(self, gid: str) -> Giveaway | None:
        return (await self._all()).get(gid)

    async def due(self, now: float) -> list[Giveaway]:
        return [g for g in (await self._all()).values() if g.status == "running" and g.ends_at <= now]

    async def newest(self, channel_id: int, status: str) -> Giveaway | None:
        found = [g for g in (await self._all()).values() if g.channel_id == channel_id and g.status == status]
        return max(found, key=lambda g: g.ends_at, default=None)

    async def tidy(self, now: float) -> None:
        items = await self._all()
        keep = {k: g for k, g in items.items() if g.status == "running" or now - g.ends_at < KEEP_ENDED_S}
        if len(keep) != len(items):
            await self._write(keep)
