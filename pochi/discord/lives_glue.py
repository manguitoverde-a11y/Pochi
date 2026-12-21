"""🔴 Discord live alerts, discord.py side: /livealerts, and checking the channels every few minutes."""
from __future__ import annotations

import asyncio
import contextlib
import logging
import time

import discord
from discord import app_commands

from .lives import MAX_PER_SERVER, LiveState, LiveStore, alert_text, channel_of, parse_check

log = logging.getLogger(__name__)
CHECK_EVERY_S = 180
NO_PINGS = discord.AllowedMentions.none()


class Lives:
    def __init__(self, store: LiveStore, runner, state: LiveState | None = None, clock=time.monotonic):
        self.store, self.runner, self.clock = store, runner, clock
        self.state = state or LiveState(quiet_first=True)
        self.client: discord.Client | None = None

    async def is_live(self, url: str) -> tuple[bool, str | None]:
        try:
            r = await self.runner.run(["streamlink", "--json", url], timeout=60, stage="downloading")
        except Exception:
            return False, None
        return parse_check(r.stdout)

    async def check_all(self) -> None:
        for url in await self.store.all_urls():
            live, title = await self.is_live(url)
            if not self.state.update(url, live, self.clock()):
                continue
            platform, name, _ = channel_of(url)
            log.info("Discord: a %s channel went live, posting the alert", platform)
            for guild_id, sub in await self.store.watchers(url):
                channel = self.client.get_channel(sub["channel"]) if self.client else None
                if channel is None:
                    continue
                pings = discord.AllowedMentions(roles=True, everyone=True, users=False) if sub.get("role") \
                    else NO_PINGS
                with contextlib.suppress(discord.HTTPException):
                    await channel.send(alert_text(platform, name, url, title, sub.get("role")), allowed_mentions=pings)

    async def loop(self) -> None:
        while True:
            try:
                await self.check_all()
            except asyncio.CancelledError:
                raise
            except Exception:
                log.exception("Discord: live check failed")
            await asyncio.sleep(CHECK_EVERY_S)

    async def add(self, interaction, link: str, channel, role) -> None:
        found = channel_of(link)
        if found is None:
            return await interaction.response.send_message(
                "🔴 Send a channel link: twitch.tv/name, kick.com/name or tiktok.com/@name", ephemeral=True)
        platform, name, url = found
        where = channel or interaction.channel
        if not await self.store.add(interaction.guild.id, url, channel_id=where.id, role_id=role.id if role else None):
            return await interaction.response.send_message(f"That's the limit of {MAX_PER_SERVER} channels here.",
                                                           ephemeral=True)
        ping = f", pinging {role.mention}" if role else ""
        await interaction.response.send_message(f"🔴 I'll post in {where.mention} when **{name}** goes live on "
                                                f"{platform}{ping}. I check every 3 minutes.", ephemeral=True,
                                                allowed_mentions=NO_PINGS)

    async def remove(self, interaction, link: str) -> None:
        found = channel_of(link)
        gone = found is not None and await self.store.remove(interaction.guild.id, found[2])
        await interaction.response.send_message("🔴 Removed." if gone else "That channel wasn't on the list.",
                                                ephemeral=True)

    async def list(self, interaction) -> None:
        subs = await self.store.list(interaction.guild.id)
        if not subs:
            return await interaction.response.send_message("No live alerts yet. Add one with /livealerts add.",
                                                           ephemeral=True)
        lines = []
        for s in subs:
            platform, name, _ = channel_of(s["url"])
            lines.append(f"• **{name}** ({platform}) → <#{s['channel']}>" + (f" · <@&{s['role']}>" if s["role"] else ""))
        await interaction.response.send_message("🔴 Live alerts:\n" + "\n".join(lines), ephemeral=True,
                                                allowed_mentions=NO_PINGS)


def lives_commands(lives: Lives) -> list:
    group = app_commands.Group(name="livealerts", description="Post when TikTok, Twitch or Kick channels go live",
                               guild_only=True, default_permissions=discord.Permissions(manage_guild=True))

    @group.command(name="add", description="Alert when a channel goes live")
    @app_commands.describe(link="twitch.tv/name, kick.com/name or tiktok.com/@name",
                           channel="Where to post (default: here)", role="A role to ping (optional)")
    async def add(interaction: discord.Interaction, link: str, channel: discord.TextChannel | None = None,
                  role: discord.Role | None = None) -> None:
        await lives.add(interaction, link, channel, role)

    @group.command(name="remove", description="Stop alerts for a channel")
    async def remove(interaction: discord.Interaction, link: str) -> None:
        await lives.remove(interaction, link)

    @group.command(name="list", description="Which channels have alerts")
    async def list_(interaction: discord.Interaction) -> None:
        await lives.list(interaction)

    return [group]
