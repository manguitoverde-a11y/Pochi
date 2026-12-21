"""🔒 Discord jail: the rules and the saved data (no discord.py here; the glue is jail_glue.py).
Each jailed person gets their own animal cell, the same one every time; their roles are saved and given back."""
from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field

from .giveaways import safe

KV_KEY = "discord_jail"
REASON_MAX = 300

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
class Cell:
    emoji: str
    name: str
    text_id: int | None = None
    voice_id: int | None = None


@dataclass
class GuildJail:
    jailed_role: int | None = None
    category: int | None = None
    more: list[int] = field(default_factory=list)                 # 🔒 Jail 2, 3...: a category holds 25 cells
    mods: set[int] = field(default_factory=set)
    cells: dict[int, Cell] = field(default_factory=dict)          # user ID -> their cell, forever
    saved_roles: dict[int, list[int]] = field(default_factory=dict)  # user ID -> roles to give back

    def categories(self) -> list[int]:
        return ([self.category] if self.category else []) + list(self.more)

    def used_animals(self) -> set[str]:
        return {c.name for c in self.cells.values()}


def pick_animal(used: set[str], rng) -> tuple[str, str]:
    """A random animal nobody in the server has. All taken: the same animals again, numbered."""
    n = 1
    while True:
        names = [(e, a if n == 1 else f"{a}-{n}") for e, a in ANIMALS]
        free = [x for x in names if x[1] not in used]
        if free:
            return rng.choice(free)
        n += 1


def cell_names(cell: Cell) -> tuple[str, str]:
    """(text channel, voice channel): '🦆-duck-cell', '🦆 Duck Cell'."""
    pretty = cell.name.replace("-", " ").title()
    return f"{cell.emoji}-{cell.name}-cell", f"{cell.emoji} {pretty} Cell"


def jail_text(user_id: int, cell: Cell, reason: str | None) -> str:
    text = f"🔒 <@{user_id}> is in the {cell_names(cell)[1]}."
    if reason:
        text += f"\nReason: {safe(' '.join(reason.split())[:REASON_MAX])}"
    return text + "\nOnly you and the moderators can see this cell."


def release_text(user_id: int) -> str:
    return f"🔓 <@{user_id}> was released. Their roles are back."


def why_not(*, is_self: bool, is_bot: bool, is_admin: bool, above_me: bool, already: bool) -> str | None:
    """Why someone can't be jailed, or None if they can."""
    if is_self:
        return "You can't jail yourself."
    if is_bot:
        return "Bots can't be jailed."
    if is_admin:
        return "Admins can't be jailed."
    if above_me:
        return "Their role is above mine, so I can't change their roles. Move my role higher first."
    if already:
        return "They're already in jail."
    return None


class JailStore:
    def __init__(self, db):
        self.db = db

    async def _all(self) -> dict:
        try:
            return json.loads(await self.db.kv_get(KV_KEY) or "{}")
        except ValueError:
            return {}

    async def get(self, guild_id: int) -> GuildJail:
        raw = (await self._all()).get(str(guild_id)) or {}
        try:
            return GuildJail(
                jailed_role=raw.get("jailed_role"), category=raw.get("category"), more=list(raw.get("more", [])),
                mods=set(raw.get("mods", [])),
                cells={int(k): Cell(**v) for k, v in raw.get("cells", {}).items()},
                saved_roles={int(k): list(v) for k, v in raw.get("saved_roles", {}).items()})
        except (TypeError, ValueError):
            return GuildJail()

    async def save(self, guild_id: int, gj: GuildJail) -> None:
        data = await self._all()
        data[str(guild_id)] = {
            "jailed_role": gj.jailed_role, "category": gj.category, "more": gj.more, "mods": sorted(gj.mods),
            "cells": {str(k): asdict(v) for k, v in gj.cells.items()},
            "saved_roles": {str(k): v for k, v in gj.saved_roles.items()}}
        await self.db.kv_set(KV_KEY, json.dumps(data))
