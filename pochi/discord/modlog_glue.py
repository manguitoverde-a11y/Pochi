"""📋 Discord mod logs, the discord.py side: /modlog, and posting to the public and private log channels."""
from __future__ import annotations

import contextlib
import logging

import discord
from discord import app_commands

from .modlog import Action, SettingsStore, private_text, public_text

log = logging.getLogger(__name__)
NO_PINGS = discord.AllowedMentions.none()


class Logger:
    def __init__(self, settings: SettingsStore):
        self.settings = settings

    async def _send(self, guild: discord.Guild, key: str, text: str | None) -> None:
        if not text:
            return
        cid = (await self.settings.get(guild.id)).get(key)
        channel = guild.get_channel(cid) if cid else None
        if channel is not None:
            with contextlib.suppress(discord.HTTPException):
                await channel.send(text[:2000], allowed_mentions=NO_PINGS)

    async def action(self, guild: discord.Guild, a: Action) -> None:
        await self._send(guild, "public", public_text(a))
        await self._send(guild, "private", private_text(a))

    async def private(self, guild: discord.Guild, text: str) -> None:
        await self._send(guild, "private", text)


def modlog_commands(settings: SettingsStore) -> list:
    group = app_commands.Group(name="modlog", description="Where Pochi posts what moderators (and she) did",
                               guild_only=True, default_permissions=discord.Permissions(manage_guild=True))

    async def _set(interaction: discord.Interaction, key: str, channel) -> None:
        await settings.set(interaction.guild.id, key, channel.id if channel else None)
        await interaction.response.send_message(f"📋 Done: {key} log {'→ ' + channel.mention if channel else 'off'}.",
                                                ephemeral=True, allowed_mentions=NO_PINGS)

    @group.command(name="private", description="Mods-only log: everything, including who did it")
    async def private(interaction: discord.Interaction, channel: discord.TextChannel) -> None:
        await _set(interaction, "private", channel)

    @group.command(name="public", description="Everyone's log: what happened and why, never who did it")
    async def public(interaction: discord.Interaction, channel: discord.TextChannel) -> None:
        await _set(interaction, "public", channel)

    @group.command(name="off", description="Stop posting to both logs")
    async def off(interaction: discord.Interaction) -> None:
        await settings.set(interaction.guild.id, "private", None)
        await settings.set(interaction.guild.id, "public", None)
        await interaction.response.send_message("📋 Both logs are off.", ephemeral=True)

    return [group]
