"""👋 Discord newcomers, discord.py side: welcome, raid guard, and corner escapees coming back.
These need the Server Members Intent switch; without it Pochi runs without them."""
from __future__ import annotations

import contextlib
import logging
import random
import time

import discord
from discord import app_commands

from .members import RAID_JOINS, RAID_WINDOW_S, RaidWatch, welcome_text
from .modlog import SettingsStore

log = logging.getLogger(__name__)
NO_PINGS = discord.AllowedMentions.none()


class Members:
    def __init__(self, settings: SettingsStore, logger, corner=None, watch: RaidWatch | None = None,
                 clock=time.monotonic, rng=None):
        self.settings, self.logger, self.corner, self.clock = settings, logger, corner, clock
        self.watch = watch or RaidWatch()
        self.rng = rng or random.Random()

    async def on_join(self, member: discord.Member) -> None:
        guild = member.guild
        if self.corner is not None:
            await self.corner.rejoined(member)
        if self.watch.add(guild.id, self.clock()):
            await self._raid(guild)
        s = await self.settings.get(guild.id)
        channel = guild.get_channel(s.get("welcome")) if s.get("welcome") else None
        if channel is not None and not member.bot:
            with contextlib.suppress(discord.HTTPException):
                await channel.send(welcome_text(member.id, guild.name, s.get("rules"), rng=self.rng),
                                   allowed_mentions=discord.AllowedMentions(users=[member], roles=False,
                                                                            everyone=False))

    async def _raid(self, guild: discord.Guild) -> None:
        try:
            await guild.edit(invites_disabled=True, reason="Pochi raid guard")
            paused = "Invites are paused: use /raid off when it's calm."
        except discord.HTTPException:
            paused = "I couldn't pause invites (I need Manage Server for that)."
        log.warning("Discord: raid guard, %d joins in %d s", RAID_JOINS, RAID_WINDOW_S)
        await self.logger.private(guild, f"🚨 **Raid guard:** {RAID_JOINS}+ people joined within a minute. {paused}")

    async def raid_off(self, interaction: discord.Interaction) -> None:
        try:
            await interaction.guild.edit(invites_disabled=False, reason="Pochi raid guard off")
        except discord.HTTPException:
            return await interaction.response.send_message("I couldn't turn invites back on (I need Manage Server).",
                                                           ephemeral=True)
        await self.logger.private(interaction.guild, f"✅ Invites are back on\n-# by <@{interaction.user.id}>")
        await interaction.response.send_message("✅ Invites are back on.", ephemeral=True)

    async def set_welcome(self, interaction, channel, rules) -> None:
        gid = interaction.guild.id
        await self.settings.set(gid, "welcome", channel.id if channel else None)
        await self.settings.set(gid, "rules", rules.id if rules else None)
        text = f"👋 I'll welcome people in {channel.mention}." if channel else "👋 Welcome messages are off."
        await interaction.response.send_message(text, ephemeral=True, allowed_mentions=NO_PINGS)


def members_commands(m: Members) -> list:
    welcome = app_commands.Group(name="welcome", description="Pochi says hi to newcomers",
                                 guild_only=True, default_permissions=discord.Permissions(manage_guild=True))

    @welcome.command(name="set", description="Where to welcome people, and your rules channel")
    @app_commands.describe(channel="Where Pochi says hi", rules="Your rules channel (optional)")
    async def set_(interaction: discord.Interaction, channel: discord.TextChannel,
                   rules: discord.TextChannel | None = None) -> None:
        await m.set_welcome(interaction, channel, rules)

    @welcome.command(name="off", description="No more welcome messages")
    async def off(interaction: discord.Interaction) -> None:
        await m.set_welcome(interaction, None, None)

    raid = app_commands.Group(name="raid", description="The raid guard", guild_only=True,
                              default_permissions=discord.Permissions(manage_guild=True))

    @raid.command(name="off", description="Turn invites back on after a raid")
    async def raid_off(interaction: discord.Interaction) -> None:
        await m.raid_off(interaction)

    return [welcome, raid]
