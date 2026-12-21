"""🎉 Discord giveaways, the discord.py side: the /giveaway commands, the draw and the timer."""
from __future__ import annotations

import asyncio
import contextlib
import logging
import random
import secrets
import time

import discord
from discord import app_commands

from .giveaways import (EMOJI, Entrant, Giveaway, GiveawayStore, announce_text, cancelled_text, ended_text,
                        parse_duration, pick_winners, post_text)

log = logging.getLogger(__name__)

CHECK_EVERY_S = 15
NO_PINGS = discord.AllowedMentions.none()
WINNER_PINGS = discord.AllowedMentions(users=True, roles=False, everyone=False, replied_user=False)


class Giveaways:
    def __init__(self, store: GiveawayStore, clock=time.time, rng=None):
        self.store, self.clock = store, clock
        self.rng = rng or random.SystemRandom()   # a fair draw: not predictable
        self.client: discord.Client | None = None
        self._lock = asyncio.Lock()

    # ---- the timer ----------------------------------------------------------------------------------
    async def loop(self) -> None:
        while True:
            try:
                for g in await self.store.due(self.clock()):
                    await self.draw(g)
                await self.store.tidy(self.clock())
            except asyncio.CancelledError:
                raise
            except Exception:
                log.exception("Discord: giveaway check failed")
            await asyncio.sleep(CHECK_EVERY_S)

    # ---- the draw -----------------------------------------------------------------------------------
    async def _message(self, g: Giveaway):
        channel = self.client.get_channel(g.channel_id) or await self.client.fetch_channel(g.channel_id)
        return channel, await channel.fetch_message(g.message_id)

    async def _entrants(self, message, g: Giveaway) -> list[Entrant]:
        reaction = next((r for r in message.reactions if str(r.emoji) == EMOJI), None)
        if reaction is None:
            return []
        users = [u async for u in reaction.users(limit=None)]
        out = []
        for u in users:
            if u.bot or (g.role_id is None and not g.min_days):
                out.append(Entrant(u.id, bot=u.bot))
                continue
            member = message.guild.get_member(u.id)
            if member is None:
                with contextlib.suppress(discord.HTTPException):
                    member = await message.guild.fetch_member(u.id)
            if member is None:
                out.append(Entrant(u.id, joined_at=None))   # left the server
                continue
            joined = member.joined_at.timestamp() if member.joined_at else 0.0
            out.append(Entrant(u.id, roles=tuple(r.id for r in member.roles), joined_at=joined))
        return out

    async def draw(self, g: Giveaway, reroll: bool = False) -> list[int]:
        async with self._lock:
            try:
                channel, message = await self._message(g)
            except discord.NotFound:
                g.status = "cancelled"   # its message or channel was deleted
                await self.store.save(g)
                log.info("Discord: a giveaway's message is gone, cancelled it")
                return []
            entrants = await self._entrants(message, g)
            winners = pick_winners(entrants, g, now=self.clock(), rng=self.rng,
                                   exclude=set(g.winner_ids) if reroll else None)
            g.status = "ended"
            g.winner_ids = (g.winner_ids + winners) if reroll else winners
            await self.store.save(g)   # saved first: a restart never draws it twice
            log.info("Discord: giveaway %s, %d winner(s) from %d entries",
                     "rerolled" if reroll else "drawn", len(winners), len(entrants))
            with contextlib.suppress(discord.HTTPException):
                await message.edit(content=ended_text(g, g.winner_ids), allowed_mentions=NO_PINGS)
            with contextlib.suppress(discord.HTTPException):
                text = announce_text(g, winners)
                if reroll and winners:
                    text = "🔄 New draw: " + text
                await channel.send(text, allowed_mentions=WINNER_PINGS)
            return winners

    # ---- the commands -------------------------------------------------------------------------------
    def _can_manage(self, interaction: discord.Interaction, g: Giveaway) -> bool:
        perms = getattr(interaction.user, "guild_permissions", None)
        return interaction.user.id == g.host_id or bool(perms and perms.manage_guild)

    async def start(self, interaction, prize: str, length: str, winners: int, role, min_days) -> None:
        seconds = parse_duration(length)
        if seconds is None:
            await interaction.response.send_message("⏱️ Time like 30m, 2h, 1d or 1h30m (1 minute to 30 days).",
                                                    ephemeral=True)
            return
        g = Giveaway(id=secrets.token_hex(4), guild_id=interaction.guild_id, channel_id=interaction.channel_id,
                     message_id=0, host_id=interaction.user.id, prize=prize, winners=winners,
                     ends_at=self.clock() + seconds, role_id=role.id if role else None, min_days=min_days)
        await interaction.response.send_message(post_text(g), allowed_mentions=NO_PINGS)
        message = await interaction.original_response()
        g.message_id = message.id
        await self.store.save(g)
        with contextlib.suppress(discord.HTTPException):
            await message.add_reaction(EMOJI)
        log.info("Discord: giveaway started")

    async def _target(self, interaction, status: str) -> Giveaway | None:
        g = await self.store.newest(interaction.channel_id, status)
        if g is None:
            word = "running" if status == "running" else "finished"
            await interaction.response.send_message(f"There's no {word} giveaway in this channel.", ephemeral=True)
            return None
        if not self._can_manage(interaction, g):
            await interaction.response.send_message("Only the host or an admin can do that.", ephemeral=True)
            return None
        return g

    async def end(self, interaction) -> None:
        g = await self._target(interaction, "running")
        if g:
            await interaction.response.send_message("🎉 Drawing now.", ephemeral=True)
            g.ends_at = self.clock()
            await self.draw(g)

    async def reroll(self, interaction) -> None:
        g = await self._target(interaction, "ended")
        if g:
            await interaction.response.send_message("🔄 Drawing a new winner.", ephemeral=True)
            await self.draw(g, reroll=True)

    async def cancel(self, interaction) -> None:
        g = await self._target(interaction, "running")
        if not g:
            return
        g.status = "cancelled"
        await self.store.save(g)
        await interaction.response.send_message("Giveaway cancelled.", ephemeral=True)
        with contextlib.suppress(discord.HTTPException):
            _, message = await self._message(g)
            await message.edit(content=cancelled_text(g), allowed_mentions=NO_PINGS)
        log.info("Discord: giveaway cancelled")


def giveaway_commands(gw: Giveaways) -> app_commands.Group:
    """/giveaway start|end|reroll|cancel. Hidden from everyone but admins until roles are allowed in
    Server Settings → Integrations → Pochi."""
    group = app_commands.Group(name="giveaway", description="Run a giveaway: people join by reacting 🎉",
                               guild_only=True, default_permissions=discord.Permissions(manage_guild=True))

    @group.command(name="start", description="Start a giveaway")
    @app_commands.describe(prize="What the winner gets", time="How long: 30m, 2h, 1d, 1h30m",
                           winners="How many winners", role="Only people with this role can win",
                           min_days="Only people in the server at least this many days")
    async def start(interaction: discord.Interaction, prize: app_commands.Range[str, 1, 200], time: str,
                    winners: app_commands.Range[int, 1, 20] = 1, role: discord.Role | None = None,
                    min_days: app_commands.Range[int, 1, 3650] | None = None) -> None:
        await gw.start(interaction, prize, time, winners, role, min_days)

    @group.command(name="end", description="End this channel's giveaway now and draw the winners")
    async def end(interaction: discord.Interaction) -> None:
        await gw.end(interaction)

    @group.command(name="reroll", description="Draw a new winner for this channel's last giveaway")
    async def reroll(interaction: discord.Interaction) -> None:
        await gw.reroll(interaction)

    @group.command(name="cancel", description="Call off this channel's giveaway")
    async def cancel(interaction: discord.Interaction) -> None:
        await gw.cancel(interaction)

    return group
