"""🔒 Discord jail, the discord.py side: /jail, /release, /jailmods, and building the cells."""
from __future__ import annotations

import asyncio
import contextlib
import logging
import random

import discord
from discord import app_commands

from .jail import Cell, GuildJail, JailStore, cell_names, jail_text, pick_animal, release_text, why_not

log = logging.getLogger(__name__)

CATEGORY = "🔒 Jail"
CATEGORY_MAX = 50   # Discord's limit of channels in one category
ROLE = "Jailed"
REASON = "Pochi jail"
NO_PINGS = discord.AllowedMentions.none()
INMATE = dict(view_channel=True, send_messages=True, read_message_history=True, connect=True, speak=True)
MOD = dict(view_channel=True, send_messages=True, read_message_history=True, connect=True, speak=True,
           manage_messages=True)


class Jail:
    def __init__(self, store: JailStore, rng=None):
        self.store = store
        self.rng = rng or random.SystemRandom()
        self._lock = asyncio.Lock()

    # ---- building it --------------------------------------------------------------------------------
    @staticmethod
    def _in_jail(channel, gj: GuildJail) -> bool:
        cats = gj.categories()
        return channel.id in cats or getattr(channel, "category_id", None) in cats

    async def _hide_everything(self, guild: discord.Guild, role: discord.Role, gj: GuildJail) -> None:
        """'Jailed can't see this' on every channel outside the jail."""
        for ch in guild.channels:
            if self._in_jail(ch, gj):
                continue
            with contextlib.suppress(discord.HTTPException):
                await ch.set_permissions(role, view_channel=False, reason=REASON)

    async def _setup(self, guild: discord.Guild, gj: GuildJail):
        role = guild.get_role(gj.jailed_role) if gj.jailed_role else None
        category = guild.get_channel(gj.category) if gj.category else None
        if category is None:
            overwrites = {guild.default_role: discord.PermissionOverwrite(view_channel=False),
                          guild.me: discord.PermissionOverwrite(manage_channels=True, manage_permissions=True,
                                                                **MOD)}
            for rid in gj.mods:
                mod = guild.get_role(rid)
                if mod is not None:
                    overwrites[mod] = discord.PermissionOverwrite(**MOD)
            category = await guild.create_category(CATEGORY, overwrites=overwrites, reason=REASON)
            gj.category = category.id
        if role is None:
            role = await guild.create_role(name=ROLE, permissions=discord.Permissions.none(), reason=REASON)
            gj.jailed_role = role.id
            await self._hide_everything(guild, role, gj)
            log.info("Discord: jail set up in a server")
        return role, category

    async def _room(self, guild: discord.Guild, gj: GuildJail, main):
        """A jail category with space for one more channel; a full jail opens '🔒 Jail 2', '🔒 Jail 3'..."""
        for cid in gj.categories():
            cat = guild.get_channel(cid)
            if cat is not None and len(cat.channels) < CATEGORY_MAX:
                return cat
        cat = await guild.create_category(f"{CATEGORY} {len(gj.categories()) + 1}", overwrites=dict(main.overwrites),
                                          reason=REASON)
        gj.more.append(cat.id)
        await self.store.save(guild.id, gj)
        log.info("Discord: the jail was full, opened another jail category")
        return cat

    async def _cell(self, guild: discord.Guild, gj: GuildJail, member: discord.Member, category):
        cell = gj.cells.get(member.id)
        if cell is None:   # their animal, from now on
            emoji, name = pick_animal(gj.used_animals(), self.rng)
            cell = gj.cells[member.id] = Cell(emoji, name)
        text_name, voice_name = cell_names(cell)
        text = guild.get_channel(cell.text_id) if cell.text_id else None
        if text is None:
            text = await guild.create_text_channel(text_name, category=await self._room(guild, gj, category),
                                                   reason=REASON)
            cell.text_id = text.id
        voice = guild.get_channel(cell.voice_id) if cell.voice_id else None
        if voice is None:
            voice = await guild.create_voice_channel(voice_name, category=await self._room(guild, gj, category),
                                                     reason=REASON)
            cell.voice_id = voice.id
        return cell, text, voice

    async def on_new_channel(self, channel) -> None:
        """A channel made later is hidden from Jailed too."""
        guild = channel.guild
        gj = await self.store.get(guild.id)
        if not gj.jailed_role or self._in_jail(channel, gj):
            return
        role = guild.get_role(gj.jailed_role)
        if role is not None:
            with contextlib.suppress(discord.HTTPException):
                await channel.set_permissions(role, view_channel=False, reason=REASON)

    # ---- jail and release ---------------------------------------------------------------------------
    async def jail(self, interaction: discord.Interaction, member: discord.Member, reason: str | None) -> None:
        guild = interaction.guild
        await interaction.response.defer(ephemeral=True, thinking=True)
        async with self._lock:
            gj = await self.store.get(guild.id)
            problem = why_not(is_self=member.id == interaction.user.id, is_bot=member.bot,
                              is_admin=member.guild_permissions.administrator,
                              above_me=member.top_role >= guild.me.top_role,
                              already=member.id in gj.saved_roles)
            if problem:
                await interaction.followup.send(problem, ephemeral=True)
                return
            try:
                role, category = await self._setup(guild, gj)
                cell, text, voice = await self._cell(guild, gj, member, category)
                await self.store.save(guild.id, gj)   # cell and jail saved before touching their roles
                keep = [r for r in member.roles if r.managed]   # bot/booster roles can't be taken away
                saved = [r.id for r in member.roles if not r.is_default() and not r.managed and r != role]
                gj.saved_roles[member.id] = saved
                await self.store.save(guild.id, gj)
                await member.edit(roles=keep + [role], reason=REASON)
                await text.set_permissions(member, reason=REASON, **INMATE)
                await voice.set_permissions(member, reason=REASON, **INMATE)
            except discord.Forbidden:
                gj.saved_roles.pop(member.id, None)
                await self.store.save(guild.id, gj)
                await interaction.followup.send("I'm missing a permission: Manage Roles or Manage Channels, and my "
                                                "role must be above theirs.", ephemeral=True)
                return
            with contextlib.suppress(discord.HTTPException):
                await text.send(jail_text(member.id, cell, reason), allowed_mentions=discord.AllowedMentions(
                    users=[member], roles=False, everyone=False))
        log.info("Discord: someone was jailed")
        await interaction.followup.send(f"🔒 Done: {member.mention} is in the {cell_names(cell)[1]}.",
                                        ephemeral=True, allowed_mentions=NO_PINGS)

    async def release(self, interaction: discord.Interaction, member: discord.Member) -> None:
        guild = interaction.guild
        await interaction.response.defer(ephemeral=True, thinking=True)
        async with self._lock:
            gj = await self.store.get(guild.id)
            if member.id not in gj.saved_roles:
                await interaction.followup.send("They're not in jail.", ephemeral=True)
                return
            ids = gj.saved_roles[member.id]
            back = [r for r in (guild.get_role(i) for i in ids) if r is not None and r < guild.me.top_role]
            keep = [r for r in member.roles if r.managed]
            try:
                await member.edit(roles=keep + back, reason=REASON)
            except discord.Forbidden:
                await interaction.followup.send("I can't give their roles back: my role must be above them.",
                                                ephemeral=True)
                return
            gj.saved_roles.pop(member.id, None)
            await self.store.save(guild.id, gj)
            cell = gj.cells.get(member.id)
            text = guild.get_channel(cell.text_id) if cell and cell.text_id else None
            voice = guild.get_channel(cell.voice_id) if cell and cell.voice_id else None
            for ch in (text, voice):
                if ch is not None:
                    with contextlib.suppress(discord.HTTPException):
                        await ch.set_permissions(member, overwrite=None, reason=REASON)
            if text is not None:
                with contextlib.suppress(discord.HTTPException):
                    await text.send(release_text(member.id), allowed_mentions=NO_PINGS)
        log.info("Discord: someone was released")
        await interaction.followup.send(f"🔓 {member.mention} is free, with their roles back.", ephemeral=True,
                                        allowed_mentions=NO_PINGS)

    # ---- moderators ---------------------------------------------------------------------------------
    async def _apply_mod(self, guild: discord.Guild, gj: GuildJail, role: discord.Role, allow: bool) -> None:
        channels = [guild.get_channel(c) for c in gj.categories()]
        for cell in gj.cells.values():
            channels += [guild.get_channel(cell.text_id), guild.get_channel(cell.voice_id)]
        for ch in channels:
            if ch is None:
                continue
            with contextlib.suppress(discord.HTTPException):
                if allow:
                    await ch.set_permissions(role, reason=REASON, **MOD)
                else:
                    await ch.set_permissions(role, overwrite=None, reason=REASON)

    async def mods(self, interaction: discord.Interaction, action: str, role: discord.Role | None) -> None:
        guild = interaction.guild
        async with self._lock:
            gj = await self.store.get(guild.id)
            if action == "list" or role is None:
                names = " ".join(f"<@&{r}>" for r in sorted(gj.mods)) or "none yet (only admins)"
                await interaction.response.send_message(f"🔒 Moderators who see the cells: {names}",
                                                        ephemeral=True, allowed_mentions=NO_PINGS)
                return
            await interaction.response.defer(ephemeral=True, thinking=True)
            if action == "add":
                gj.mods.add(role.id)
            else:
                gj.mods.discard(role.id)
            await self.store.save(guild.id, gj)
            await self._apply_mod(guild, gj, role, allow=action == "add")
        word = "can now see" if action == "add" else "no longer sees"
        await interaction.followup.send(f"🔒 {role.mention} {word} the cells.", ephemeral=True,
                                        allowed_mentions=NO_PINGS)


def jail_commands(jail: Jail) -> list:
    """/jail and /release for anyone with Timeout Members; /jailmods for admins (Manage Server).
    Both can be narrowed in Server Settings → Integrations → Pochi."""

    @app_commands.command(name="jail", description="Lock someone in their own cell while you look into it")
    @app_commands.guild_only()
    @app_commands.default_permissions(moderate_members=True)
    @app_commands.describe(user="Who goes to jail", reason="Why (they'll see it in their cell)")
    async def jail_cmd(interaction: discord.Interaction, user: discord.Member,
                       reason: app_commands.Range[str, 1, 300] | None = None) -> None:
        await jail.jail(interaction, user, reason)

    @app_commands.command(name="release", description="Let someone out of jail and give their roles back")
    @app_commands.guild_only()
    @app_commands.default_permissions(moderate_members=True)
    @app_commands.describe(user="Who to let out")
    async def release_cmd(interaction: discord.Interaction, user: discord.Member) -> None:
        await jail.release(interaction, user)

    mods = app_commands.Group(name="jailmods", description="Which moderator roles can see the jail cells",
                              guild_only=True, default_permissions=discord.Permissions(manage_guild=True))

    @mods.command(name="add", description="Let a moderator role see every cell")
    async def add(interaction: discord.Interaction, role: discord.Role) -> None:
        await jail.mods(interaction, "add", role)

    @mods.command(name="remove", description="Stop a role from seeing the cells")
    async def remove(interaction: discord.Interaction, role: discord.Role) -> None:
        await jail.mods(interaction, "remove", role)

    @mods.command(name="list", description="Which roles can see the cells")
    async def list_(interaction: discord.Interaction) -> None:
        await jail.mods(interaction, "list", None)

    return [jail_cmd, release_cmd, mods]
