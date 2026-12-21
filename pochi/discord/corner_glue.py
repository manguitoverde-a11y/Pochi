"""🦆 Discord corner, the discord.py side: /cornersetup, /corner, /release, /cornermods.
One channel (#the-corner, or one the admins pick); each person gets a private thread inside it."""
from __future__ import annotations

import asyncio
import contextlib
import logging
import random
import time

import discord
from discord import app_commands

from .corner import (CHANNEL, COMPROMISED, ROLE, CornerStore, GuildCorner, Spot, case_text, channel_note, pick_animal,
                     release_text, thread_name, why_not)

from .modlog import Action

log = logging.getLogger(__name__)

REASON = "Pochi corner"
NO_PINGS = discord.AllowedMentions.none()
WEEK_MIN = 10080   # threads auto-archive after a week of quiet; Pochi reopens them when needed

# In the corner channel: the person reads it and writes only in their own thread.
CORNERED = dict(view_channel=True, read_message_history=True, send_messages=False,
                send_messages_in_threads=True, create_public_threads=False, create_private_threads=False,
                add_reactions=False)
MOD = dict(view_channel=True, read_message_history=True, send_messages=True, send_messages_in_threads=True,
           manage_threads=True, manage_messages=True)
POCHI = dict(MOD, create_private_threads=True, manage_channels=True, manage_permissions=True)


class Corner:
    def __init__(self, store: CornerStore, rng=None, clock=time.time, logger=None):
        self.store, self.clock, self.logger = store, clock, logger
        self.rng = rng or random.SystemRandom()
        self._lock = asyncio.Lock()

    # ---- setting it up ------------------------------------------------------------------------------
    def _overwrites(self, guild: discord.Guild, gc: GuildCorner, role: discord.Role) -> dict:
        ow = {guild.default_role: discord.PermissionOverwrite(view_channel=False),
              role: discord.PermissionOverwrite(**CORNERED),
              guild.me: discord.PermissionOverwrite(**POCHI)}
        for rid in gc.mods:
            mod = guild.get_role(rid)
            if mod is not None:
                ow[mod] = discord.PermissionOverwrite(**MOD)
        return ow

    async def _hide_everything(self, guild: discord.Guild, role: discord.Role, gc: GuildCorner) -> None:
        """Someone in the corner sees nothing else in the server."""
        for ch in guild.channels:
            if ch.id == gc.channel or isinstance(ch, discord.Thread):
                continue
            with contextlib.suppress(discord.HTTPException):
                await ch.set_permissions(role, view_channel=False, reason=REASON)

    async def ensure(self, guild: discord.Guild, gc: GuildCorner, picked=None) -> tuple:
        """The role and the channel, (re)built if missing. picked: an existing channel the admin chose."""
        role = guild.get_role(gc.role) if gc.role else None
        new_role = role is None
        if new_role:
            role = await guild.create_role(name=ROLE, permissions=discord.Permissions.none(), reason=REASON)
            gc.role = role.id
        channel = picked or (guild.get_channel(gc.channel) if gc.channel else None)
        fresh = channel is None
        if fresh:
            channel = await guild.create_text_channel(CHANNEL, overwrites=self._overwrites(guild, gc, role),
                                                      reason=REASON)
        elif picked is not None or new_role:
            await channel.edit(overwrites=self._overwrites(guild, gc, role), reason=REASON)
        if fresh or picked is not None:
            gc.channel = channel.id
            with contextlib.suppress(discord.HTTPException):
                note = await channel.send(channel_note(), allowed_mentions=NO_PINGS)
                await note.pin(reason=REASON)
        await self.store.save(guild.id, gc)
        if new_role or picked is not None:
            await self._hide_everything(guild, role, gc)
            log.info("Discord: the corner is set up in a server")
        return role, channel

    async def on_new_channel(self, channel) -> None:
        """A channel made later is hidden from people in the corner too."""
        guild = channel.guild
        gc = await self.store.get(guild.id)
        role = guild.get_role(gc.role) if gc.role else None
        if role is None or channel.id == gc.channel:
            return
        with contextlib.suppress(discord.HTTPException):
            await channel.set_permissions(role, view_channel=False, reason=REASON)

    async def _thread(self, guild: discord.Guild, channel, spot: Spot):
        """Their thread, by its saved ID (reopened if archived), or a new private one."""
        thread = None
        if spot.thread_id:
            thread = guild.get_thread(spot.thread_id)
            if thread is None:
                with contextlib.suppress(discord.HTTPException):
                    thread = await guild.fetch_channel(spot.thread_id)
            if thread is not None and thread.parent_id != channel.id:
                thread = None   # the corner moved to another channel: a fresh thread there
        if thread is None:
            thread = await channel.create_thread(name=thread_name(spot), type=discord.ChannelType.private_thread,
                                                 invitable=False, auto_archive_duration=WEEK_MIN, reason=REASON)
            spot.thread_id = thread.id
        elif thread.archived or thread.locked:
            await thread.edit(archived=False, locked=False, reason=REASON)
        return thread

    # ---- the commands -------------------------------------------------------------------------------
    async def setup(self, interaction: discord.Interaction, picked) -> None:
        await interaction.response.defer(ephemeral=True, thinking=True)
        async with self._lock:
            gc = await self.store.get(interaction.guild.id)
            try:
                _, channel = await self.ensure(interaction.guild, gc, picked=picked)
            except discord.Forbidden:
                await interaction.followup.send("I'm missing a permission: Manage Roles, Manage Channels or Manage "
                                                "Threads.", ephemeral=True)
                return
        await interaction.followup.send(
            f"🦆 The corner is ready: {channel.mention}. Only people sent there and moderators can see it.\n"
            f"Add moderator roles with /cornermods add.", ephemeral=True, allowed_mentions=NO_PINGS)

    # ---- in and out (for commands and for Pochi herself) ---------------------------------------------
    async def put(self, guild: discord.Guild, member: discord.Member, reason: str, mod_id: int | None,
                  note: str | None = None):
        """Send someone to the corner. Returns (problem, spot, thread): problem is None when it worked.
        mod_id None: Pochi did it on her own (scam guard, third warning). note: an extra line in their thread."""
        async with self._lock:
            gc = await self.store.get(guild.id)
            problem = why_not(is_self=member.id == mod_id, is_bot=member.bot,
                              is_admin=member.guild_permissions.administrator,
                              above_me=member.top_role >= guild.me.top_role, already=member.id in gc.saved_roles)
            if problem:
                return problem, None, None
            spot = gc.spots.get(member.id)
            if spot is None:   # their animal, from now on
                spot = gc.spots[member.id] = Spot(*pick_animal(gc.used_animals(), self.rng))
            try:
                role, channel = await self.ensure(guild, gc)
                thread = await self._thread(guild, channel, spot)
                keep = [r for r in member.roles if r.managed]   # bot/booster roles can't be taken away
                gc.saved_roles[member.id] = [r.id for r in member.roles
                                             if not r.is_default() and not r.managed and r != role]
                spot.cases += 1
                await self.store.save(guild.id, gc)   # saved before their roles change
                await member.edit(roles=keep + [role], reason=REASON)
                await thread.add_user(member)
            except discord.Forbidden:
                gc.saved_roles.pop(member.id, None)
                await self.store.save(guild.id, gc)
                return ("I'm missing a permission (Manage Roles, Manage Channels or Manage Threads), or my role "
                        "isn't above theirs."), None, None
            text = case_text(member.id, spot, reason, when=self.clock())
            if note:
                text += f"\n\n{note}"
            with contextlib.suppress(discord.HTTPException):
                await thread.send(text, allowed_mentions=discord.AllowedMentions(users=[member], roles=False,
                                                                                 everyone=False))
        log.info("Discord: someone was sent to the corner")
        if self.logger is not None:
            await self.logger.action(guild, Action("scam" if note == COMPROMISED else "corner", member.id, reason,
                                                   mod_id=mod_id))
        return None, spot, thread

    async def let_out(self, guild: discord.Guild, member: discord.Member, mod_id: int | None) -> str | None:
        async with self._lock:
            gc = await self.store.get(guild.id)
            if member.id not in gc.saved_roles:
                return "They're not in the corner."
            back = [r for r in (guild.get_role(i) for i in gc.saved_roles[member.id])
                    if r is not None and r < guild.me.top_role]   # deleted roles are skipped
            keep = [r for r in member.roles if r.managed]
            try:
                await member.edit(roles=keep + back, reason=REASON)
            except discord.Forbidden:
                return "I can't give their roles back: my role must be above them."
            gc.saved_roles.pop(member.id, None)
            await self.store.save(guild.id, gc)
            spot = gc.spots.get(member.id)
            thread = guild.get_thread(spot.thread_id) if spot and spot.thread_id else None
            if thread is None and spot and spot.thread_id:
                with contextlib.suppress(discord.HTTPException):
                    thread = await guild.fetch_channel(spot.thread_id)
            if thread is not None:   # the thread stays as the record: closed, locked, kept
                with contextlib.suppress(discord.HTTPException):
                    await thread.send(release_text(member.id), allowed_mentions=NO_PINGS)
                    await thread.remove_user(member)
                    await thread.edit(archived=True, locked=True, reason=REASON)
        log.info("Discord: someone left the corner")
        if self.logger is not None:
            await self.logger.action(guild, Action("release", member.id, mod_id=mod_id))
        return None

    async def rejoined(self, member: discord.Member) -> None:
        """Left the server to escape the corner: straight back in (needs the Server Members Intent)."""
        gc = await self.store.get(member.guild.id)
        if member.id not in gc.saved_roles:
            return
        role = member.guild.get_role(gc.role) if gc.role else None
        spot = gc.spots.get(member.id)
        with contextlib.suppress(discord.HTTPException):
            if role is not None:
                await member.add_roles(role, reason=REASON)
            thread = member.guild.get_thread(spot.thread_id) if spot and spot.thread_id else None
            if thread is None and spot and spot.thread_id:
                thread = await member.guild.fetch_channel(spot.thread_id)
            if thread is not None:
                if thread.archived:
                    await thread.edit(archived=False, reason=REASON)
                await thread.add_user(member)
        log.info("Discord: someone rejoined while in the corner, back in")

    # ---- the commands -------------------------------------------------------------------------------
    async def send(self, interaction: discord.Interaction, member: discord.Member, reason: str) -> None:
        await interaction.response.defer(ephemeral=True, thinking=True)
        problem, spot, thread = await self.put(interaction.guild, member, reason, interaction.user.id)
        if problem:
            await interaction.followup.send(problem, ephemeral=True)
            return
        await interaction.followup.send(f"{spot.emoji} Done: {member.mention} is in {thread.mention}.",
                                        ephemeral=True, allowed_mentions=NO_PINGS)

    async def release(self, interaction: discord.Interaction, member: discord.Member) -> None:
        await interaction.response.defer(ephemeral=True, thinking=True)
        problem = await self.let_out(interaction.guild, member, interaction.user.id)
        if problem:
            await interaction.followup.send(problem, ephemeral=True)
            return
        await interaction.followup.send(f"🔓 {member.mention} is out, with their roles back.", ephemeral=True,
                                        allowed_mentions=NO_PINGS)

    async def mods(self, interaction: discord.Interaction, action: str, role: discord.Role | None) -> None:
        guild = interaction.guild
        async with self._lock:
            gc = await self.store.get(guild.id)
            if action == "list" or role is None:
                names = " ".join(f"<@&{r}>" for r in sorted(gc.mods)) or "none yet (only admins)"
                await interaction.response.send_message(f"🦆 Moderators of the corner: {names}", ephemeral=True,
                                                        allowed_mentions=NO_PINGS)
                return
            if action == "add":
                gc.mods.add(role.id)
            else:
                gc.mods.discard(role.id)
            await self.store.save(guild.id, gc)
            channel = guild.get_channel(gc.channel) if gc.channel else None
            if channel is not None:
                with contextlib.suppress(discord.HTTPException):
                    if action == "add":
                        await channel.set_permissions(role, reason=REASON, **MOD)
                    else:
                        await channel.set_permissions(role, overwrite=None, reason=REASON)
        word = "can now see and manage" if action == "add" else "no longer sees"
        await interaction.response.send_message(f"🦆 {role.mention} {word} the corner.", ephemeral=True,
                                                allowed_mentions=NO_PINGS)


def corner_commands(corner: Corner) -> list:
    """/corner and /release: anyone with Timeout Members. /cornersetup and /cornermods: admins (Manage Server).
    All can be narrowed in Server Settings → Integrations → Pochi."""

    @app_commands.command(name="cornersetup", description="Set up the corner: pick a channel, or I'll make one")
    @app_commands.guild_only()
    @app_commands.default_permissions(manage_guild=True)
    @app_commands.describe(channel="An existing channel to use (leave empty and I'll create #the-corner)")
    async def setup_cmd(interaction: discord.Interaction, channel: discord.TextChannel | None = None) -> None:
        await corner.setup(interaction, channel)

    @app_commands.command(name="corner", description="Send someone to the corner for a time-out")
    @app_commands.guild_only()
    @app_commands.default_permissions(moderate_members=True)
    @app_commands.describe(user="Who goes to the corner", reason="Why (required, they'll see it)")
    async def corner_cmd(interaction: discord.Interaction, user: discord.Member,
                         reason: app_commands.Range[str, 5, 300]) -> None:
        await corner.send(interaction, user, reason)

    @app_commands.command(name="release", description="Let someone out of the corner and give their roles back")
    @app_commands.guild_only()
    @app_commands.default_permissions(moderate_members=True)
    @app_commands.describe(user="Who to let out")
    async def release_cmd(interaction: discord.Interaction, user: discord.Member) -> None:
        await corner.release(interaction, user)

    mods = app_commands.Group(name="cornermods", description="Which moderator roles look after the corner",
                              guild_only=True, default_permissions=discord.Permissions(manage_guild=True))

    @mods.command(name="add", description="Let a moderator role see every corner thread")
    async def add(interaction: discord.Interaction, role: discord.Role) -> None:
        await corner.mods(interaction, "add", role)

    @mods.command(name="remove", description="Stop a role from seeing the corner")
    async def remove(interaction: discord.Interaction, role: discord.Role) -> None:
        await corner.mods(interaction, "remove", role)

    @mods.command(name="list", description="Which roles look after the corner")
    async def list_(interaction: discord.Interaction) -> None:
        await corner.mods(interaction, "list", None)

    return [setup_cmd, corner_cmd, release_cmd, mods]
