"""🦆 Discord corner (a time-out corner, not a jail): the rules and the saved data. No discord.py here; the
glue is corner_glue.py. Each person sent to the corner gets their own private thread with a random animal,
the same one every time, saved by its ID. Their roles are saved and given back on release."""
from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field

from .giveaways import safe

KV_KEY = "discord_corner"
REASON_MAX = 300
CHANNEL = "the-corner"
ROLE = "In the corner"

ANIMALS = [
    ("🦆", "duck"), ("🐸", "frog"), ("🐧", "penguin"), ("🦔", "hedgehog"), ("🐢", "turtle"), ("🦥", "sloth"),
    ("🐙", "octopus"), ("🦩", "flamingo"), ("🐌", "snail"), ("🦦", "otter"), ("🐹", "hamster"), ("🦝", "raccoon"),
    ("🐊", "crocodile"), ("🦘", "kangaroo"), ("🐿️", "chipmunk"), ("🦭", "seal"), ("🐡", "pufferfish"),
    ("🦀", "crab"), ("🐝", "bee"), ("🦒", "giraffe"), ("🐨", "koala"), ("🐼", "panda"), ("🦙", "llama"),
    ("🦚", "peacock"), ("🦜", "parrot"), ("🦉", "owl"), ("🐷", "pig"), ("🐮", "cow"), ("🐐", "goat"),
    ("🦨", "skunk"), ("🦫", "beaver"), ("🐳", "whale"), ("🦈", "shark"), ("🦑", "squid"), ("🦞", "lobster"),
    ("🐞", "ladybug"), ("🦗", "cricket"), ("🦎", "lizard"), ("🐍", "snake"), ("🦛", "hippo"), ("🦏", "rhino"),
    ("🐫", "camel"), ("🦃", "turkey"), ("🐓", "rooster"), ("🦢", "swan"), ("🐰", "bunny"), ("🦡", "badger"),
]


@dataclass
class Spot:
    """A person's place in the corner: their animal and their private thread (by ID), for good."""
    emoji: str
    name: str
    thread_id: int | None = None
    cases: int = 0


@dataclass
class GuildCorner:
    role: int | None = None
    channel: int | None = None
    mods: set[int] = field(default_factory=set)
    spots: dict[int, Spot] = field(default_factory=dict)            # user ID -> their spot
    saved_roles: dict[int, list[int]] = field(default_factory=dict)  # user ID -> roles to give back

    def used_animals(self) -> set[str]:
        return {s.name for s in self.spots.values()}


def pick_animal(used: set[str], rng) -> tuple[str, str]:
    """A random animal nobody in the server has. All taken: the same animals again, numbered."""
    n = 1
    while True:
        free = [(e, a if n == 1 else f"{a}-{n}") for e, a in ANIMALS]
        free = [x for x in free if x[1] not in used]
        if free:
            return rng.choice(free)
        n += 1


def thread_name(spot: Spot) -> str:
    return f"{spot.emoji} {spot.name.replace('-', ' ').title()}'s Corner"


def case_text(user_id: int, spot: Spot, reason: str, *, when: float) -> str:
    """Why, when and what now. Who sent them stays in the private log."""
    why = safe(" ".join(reason.split())[:REASON_MAX])
    return (f"{spot.emoji} **Case #{spot.cases} for <@{user_id}>**\n"
            f"**Why:** {why}\n"
            f"**When:** <t:{int(when)}:f>\n"
            f"**What now:** only you and the moderators can see this. Explain your side here, and a moderator "
            f"will review it. When it's done, your roles come back as they were.")


def release_text(user_id: int) -> str:
    return f"🔓 <@{user_id}> is out of the corner. Their roles are back. This case is closed."


COMPROMISED = ("It looks like your account was compromised and sent scam links, so I deleted them and saved your "
               "roles. Change your password and turn on 2FA, then reply here: a moderator will check and let you out.")


def channel_note() -> str:
    return ("🦆 **The corner**\nIf you can see this, a moderator sent you here for a little time-out. "
            "Your own private thread is below: only you and the moderators can read it. Tell your side there.")


def why_not(*, is_self: bool, is_bot: bool, is_admin: bool, above_me: bool, already: bool) -> str | None:
    if is_self:
        return "You can't send yourself to the corner."
    if is_bot:
        return "Bots can't go to the corner."
    if is_admin:
        return "Admins can't go to the corner."
    if above_me:
        return "Their role is above mine, so I can't change their roles. Move my role higher first."
    if already:
        return "They're already in the corner."
    return None


class CornerStore:
    def __init__(self, db):
        self.db = db

    async def _all(self) -> dict:
        try:
            return json.loads(await self.db.kv_get(KV_KEY) or "{}")
        except ValueError:
            return {}

    async def get(self, guild_id: int) -> GuildCorner:
        raw = (await self._all()).get(str(guild_id)) or {}
        try:
            return GuildCorner(role=raw.get("role"), channel=raw.get("channel"), mods=set(raw.get("mods", [])),
                               spots={int(k): Spot(**v) for k, v in raw.get("spots", {}).items()},
                               saved_roles={int(k): list(v) for k, v in raw.get("saved_roles", {}).items()})
        except (TypeError, ValueError):
            return GuildCorner()

    async def save(self, guild_id: int, gc: GuildCorner) -> None:
        data = await self._all()
        data[str(guild_id)] = {"role": gc.role, "channel": gc.channel, "mods": sorted(gc.mods),
                               "spots": {str(k): asdict(v) for k, v in gc.spots.items()},
                               "saved_roles": {str(k): v for k, v in gc.saved_roles.items()}}
        await self.db.kv_set(KV_KEY, json.dumps(data))
