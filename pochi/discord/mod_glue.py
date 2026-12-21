"""🛠️ Discord moderation through Pochi: /kick /ban /timeout /untimeout /warn /warnings /purge.
Public logs never name the moderator; the person gets a DM with what happened and why."""
from __future__ import annotations

import contextlib
import datetime as dt
import logging
import time

import discord
from discord import app_commands

from .modlog import Action
from .moderation import WARNINGS_FOR_CORNER, WarnStore, dm_text, timeout_seconds, why_not_act

log = logging.getLogger(__name__)
NO_PINGS = discord.AllowedMentions.none()
PURGE_SCAN = 500


class Moderation:
    def __init__(self, warns: WarnStore, logger, corner=None, clock=time.time):
        self.warns, self.logger, self.corner, self.clock = warns, logger, corner, clock

    def _problem(self, interaction: discord.Interaction, member: discord.Member) -> str | None:
        return why_not_act(is_self=member.id == interaction.user.id, is_bot=member.bot,
                           is_admin=member.guild_permissions.administrator,
                           above_me=member.top_role >= interaction.guild.me.top_role)

    async def _dm(self, member: discord.Member, text: str) -> bool:
        try:
            await member.send(text, allowed_mentions=NO_PINGS)
            return True
        except discord.HTTPException:
            return False   # DMs closed: the action still happens

    async def _done(self, interaction: discord.Interaction, text: str) -> None:
        await interaction.followup.send(text, ephemeral=True, allowed_mentions=NO_PINGS)

    async def kick(self, interaction, member, reason) -> None:
        await interaction.response.defer(ephemeral=True, thinking=True)
        if problem := self._problem(interaction, member):
            return await self._done(interaction, problem)
        dm = await self._dm(member, dm_text("kick", interaction.guild.name, reason))
        try:
            await member.kick(reason=reason[:500])
        except discord.Forbidden:
            return await self._done(interaction, "I'm missing the Kick Members permission.")
        log.info("Discord: someone was kicked")
        await self.logger.action(interaction.guild, Action("kick", member.id, reason, mod_id=interaction.user.id,
                                                           extra="DM sent" if dm else "DM closed"))
        await self._done(interaction, f"👢 {member.mention} was kicked.")

    async def ban(self, interaction, member, reason, delete_days: int) -> None:
        await interaction.response.defer(ephemeral=True, thinking=True)
        if problem := self._problem(interaction, member):
            return await self._done(interaction, problem)
        dm = await self._dm(member, dm_text("ban", interaction.guild.name, reason))
        try:
            await member.ban(reason=reason[:500], delete_message_seconds=delete_days * 86400)
        except discord.Forbidden:
            return await self._done(interaction, "I'm missing the Ban Members permission.")
        log.info("Discord: someone was banned")
        await self.logger.action(interaction.guild, Action("ban", member.id, reason, mod_id=interaction.user.id,
                                                           extra="DM sent" if dm else "DM closed"))
        await self._done(interaction, f"🔨 {member.mention} was banned.")

    async def timeout(self, interaction, member, length: str, reason) -> None:
        seconds = timeout_seconds(length)
        if seconds is None:
            return await interaction.response.send_message("⏱️ Time like 10m, 1h, 1d (1 minute to 28 days).",
                                                           ephemeral=True)
        await interaction.response.defer(ephemeral=True, thinking=True)
        if problem := self._problem(interaction, member):
            return await self._done(interaction, problem)
        until = self.clock() + seconds
        try:
            await member.timeout(dt.timedelta(seconds=seconds), reason=reason[:500])
        except discord.Forbidden:
            return await self._done(interaction, "I'm missing the Timeout Members permission.")
        dm = await self._dm(member, dm_text("timeout", interaction.guild.name, reason, until=until))
        log.info("Discord: someone was timed out")
        await self.logger.action(interaction.guild, Action("timeout", member.id, reason, mod_id=interaction.user.id,
                                                           until=until, extra="DM sent" if dm else "DM closed"))
        await self._done(interaction, f"⏳ {member.mention} is timed out until <t:{int(until)}:f>.")

    async def untimeout(self, interaction, member) -> None:
        await interaction.response.defer(ephemeral=True, thinking=True)
        try:
            await member.timeout(None, reason="Pochi: timeout lifted")
        except discord.Forbidden:
            return await self._done(interaction, "I'm missing the Timeout Members permission.")
        await self.logger.action(interaction.guild, Action("untimeout", member.id, mod_id=interaction.user.id))
        await self._done(interaction, f"⏳ {member.mention}'s timeout was lifted.")

    async def warn(self, interaction, member, reason) -> None:
        await interaction.response.defer(ephemeral=True, thinking=True)
        if problem := self._problem(interaction, member):
            return await self._done(interaction, problem)
        count = await self.warns.add(interaction.guild.id, member.id, reason, mod_id=interaction.user.id,
                                     when=self.clock())
        await self._dm(member, dm_text("warn", interaction.guild.name, reason, count=count))
        log.info("Discord: someone was warned")
        await self.logger.action(interaction.guild, Action("warn", member.id, reason, mod_id=interaction.user.id,
                                                           count=count))
        text = f"⚠️ {member.mention} has {count} warning(s)."
        if count % WARNINGS_FOR_CORNER == 0 and self.corner is not None:
            problem, spot, thread = await self.corner.put(
                interaction.guild, member, f"{count} warnings. Last one: {reason}", None)
            text += " That's the limit, so they went to the corner." if not problem else f" Corner: {problem}"
        await self._done(interaction, text)

    async def warnings(self, interaction, member, clear: bool) -> None:
        if clear:
            await self.warns.clear(interaction.guild.id, member.id)
            await self.logger.private(interaction.guild, f"🧽 <@{member.id}>'s warnings were cleared\n"
                                                         f"-# by <@{interaction.user.id}>")
            return await interaction.response.send_message(f"🧽 {member.mention}'s warnings are cleared.",
                                                           ephemeral=True, allowed_mentions=NO_PINGS)
        items = await self.warns.list(interaction.guild.id, member.id)
        if not items:
            return await interaction.response.send_message(f"{member.mention} has no warnings.", ephemeral=True,
                                                           allowed_mentions=NO_PINGS)
        lines = [f"{i}. <t:{int(w['when'])}:d> {w['reason']} · by <@{w['mod']}>" for i, w in enumerate(items, 1)]
        await interaction.response.send_message(f"⚠️ {member.mention}: {len(items)} warning(s)\n" + "\n".join(lines),
                                                ephemeral=True, allowed_mentions=NO_PINGS)

    async def purge(self, interaction, member, count: int) -> None:
        await interaction.response.defer(ephemeral=True, thinking=True)
        left = [count]

        def theirs(message) -> bool:
            if left[0] > 0 and message.author.id == member.id:
                left[0] -= 1
                return True
            return False
        try:
            gone = await interaction.channel.purge(limit=PURGE_SCAN, check=theirs, reason="Pochi purge")
        except discord.Forbidden:
            return await self._done(interaction, "I'm missing Manage Messages or Read Message History here.")
        self.logger.quiet(m.id for m in gone)
        log.info("Discord: purged %d message(s)", len(gone))
        await self.logger.action(interaction.guild, Action("purge", member.id, mod_id=interaction.user.id,
                                                           count=len(gone)))
        await self._done(interaction, f"🧹 Deleted {len(gone)} message(s) from {member.mention}.")


def mod_commands(mod: Moderation) -> list:
    def command(name, description, perm):
        def wrap(fn):
            fn = app_commands.default_permissions(**{perm: True})(fn)
            fn = app_commands.guild_only()(fn)
            return app_commands.command(name=name, description=description)(fn)
        return wrap

    @command("kick", "Kick someone (they get a DM with the reason)", "kick_members")
    @app_commands.describe(user="Who", reason="Why (shown in the public log)")
    async def kick(interaction: discord.Interaction, user: discord.Member,
                   reason: app_commands.Range[str, 3, 300]) -> None:
        await mod.kick(interaction, user, reason)

    @command("ban", "Ban someone (they get a DM with the reason)", "ban_members")
    @app_commands.describe(user="Who", reason="Why (shown in the public log)",
                           delete_days="Also delete their messages from the last 0-7 days")
    async def ban(interaction: discord.Interaction, user: discord.Member, reason: app_commands.Range[str, 3, 300],
                  delete_days: app_commands.Range[int, 0, 7] = 0) -> None:
        await mod.ban(interaction, user, reason, delete_days)

    @command("timeout", "Mute someone for a while", "moderate_members")
    @app_commands.describe(user="Who", time="How long: 10m, 1h, 1d (up to 28d)", reason="Why")
    async def timeout(interaction: discord.Interaction, user: discord.Member, time: str,
                      reason: app_commands.Range[str, 3, 300]) -> None:
        await mod.timeout(interaction, user, time, reason)

    @command("untimeout", "Lift someone's timeout", "moderate_members")
    async def untimeout(interaction: discord.Interaction, user: discord.Member) -> None:
        await mod.untimeout(interaction, user)

    @command("warn", f"Warn someone (every {WARNINGS_FOR_CORNER}rd warning sends them to the corner)",
             "moderate_members")
    @app_commands.describe(user="Who", reason="Why")
    async def warn(interaction: discord.Interaction, user: discord.Member,
                   reason: app_commands.Range[str, 3, 300]) -> None:
        await mod.warn(interaction, user, reason)

    @command("warnings", "See someone's warnings (only you see the answer)", "moderate_members")
    @app_commands.describe(user="Who", clear="Erase all their warnings")
    async def warnings(interaction: discord.Interaction, user: discord.Member, clear: bool = False) -> None:
        await mod.warnings(interaction, user, clear)

    @command("purge", "Delete someone's last messages in this channel", "manage_messages")
    @app_commands.describe(user="Whose messages", count="How many (1-100)")
    async def purge(interaction: discord.Interaction, user: discord.Member,
                    count: app_commands.Range[int, 1, 100]) -> None:
        await mod.purge(interaction, user, count)

    return [kick, ban, timeout, untimeout, warn, warnings, purge]
