"""🎮 Discord front door (discord.py): watches servers Pochi is in and quietly replies with fixed link previews.
Everything Discord-side stays here: if Discord is down or the token is wrong, Telegram Pochi carries on."""
from __future__ import annotations

import asyncio
import contextlib
import logging
from urllib.parse import urlsplit

import discord

from .errors import BadToken
from .giveaway_glue import Giveaways, giveaway_commands
from .corner_glue import Corner, corner_commands
from .modlog import SettingsStore
from .guard_glue import Guard
from .lives_glue import Lives, lives_commands
from .members_glue import Members, members_commands
from .mod_glue import Moderation, mod_commands
from .modlog_glue import modlog_commands
from .token import DiscordToken
from .watcher import Replies, Watcher, reply_text

log = logging.getLogger(__name__)

RETRY_S = 300   # Discord unreachable at start-up: try again every 5 minutes


def quiet_library() -> None:
    """discord.py talks a lot (voice warnings, 'logging in', 'session invalidated'). Pochi's own lines say
    what matters, so only its real errors get through."""
    discord.VoiceClient.warn_nacl = False
    logging.getLogger("discord.client").setLevel(logging.ERROR)
    logging.getLogger("discord.gateway").setLevel(logging.WARNING)


def _intents(members: bool = True) -> discord.Intents:
    intents = discord.Intents.none()
    intents.guilds = True
    intents.guild_messages = True
    intents.message_content = True   # to see the links (the "Message Content Intent" switch on the Bot tab)
    intents.members = members        # welcome, raid guard, corner rejoins ("Server Members Intent" switch)
    return intents


class _Client(discord.Client):
    def __init__(self, front: "DiscordFront"):
        super().__init__(intents=_intents(front.want_members), allowed_mentions=discord.AllowedMentions.none(),
                         max_messages=2000)
        self.front = front
        self.tree = discord.app_commands.CommandTree(self)
        if front.giveaways is not None:
            self.tree.add_command(giveaway_commands(front.giveaways))
        if front.corner is not None:
            for command in corner_commands(front.corner):
                self.tree.add_command(command)
        if front.settings is not None:
            for command in modlog_commands(front.settings):
                self.tree.add_command(command)
        if front.mod is not None:
            for command in mod_commands(front.mod):
                self.tree.add_command(command)
        if front.members is not None:
            for command in members_commands(front.members):
                self.tree.add_command(command)
        if front.lives is not None:
            for command in lives_commands(front.lives):
                self.tree.add_command(command)

    async def setup_hook(self) -> None:
        """Once per login: the slash commands, and the giveaway timer."""
        try:
            await self.tree.sync()
        except discord.HTTPException:
            log.warning("Discord: couldn't publish the slash commands")
        for name, part in (("giveaways", self.front.giveaways), ("lives", self.front.lives)):
            if part is not None:   # background checks: giveaway timers, live channels
                part.client = self
                self.front.timers.append(asyncio.create_task(part.loop(), name=f"discord-{name}"))

    async def on_ready(self) -> None:
        log.info("Discord: online in %d server(s)", len(self.guilds))

    async def on_message(self, message: discord.Message) -> None:
        await self.front.on_message(message)

    async def on_raw_message_delete(self, payload: discord.RawMessageDeleteEvent) -> None:
        await self.front.on_deleted(payload.channel_id, payload.message_id)
        if self.front.guard is not None:
            await self.front.guard.on_delete(payload.cached_message)

    async def on_member_join(self, member: discord.Member) -> None:
        if self.front.members is not None:
            try:
                await self.front.members.on_join(member)
            except Exception:
                log.exception("Discord: handling a new member failed")

    async def on_message_edit(self, before: discord.Message, after: discord.Message) -> None:
        if self.front.guard is not None:
            await self.front.guard.on_edit(before, after)

    async def on_guild_channel_create(self, channel) -> None:
        if self.front.corner is not None:
            await self.front.corner.on_new_channel(channel)


class DiscordFront:
    def __init__(self, store: DiscordToken, watcher: Watcher, notify, replies: Replies | None = None,
                 giveaways: Giveaways | None = None, corner: Corner | None = None,
                 settings: SettingsStore | None = None, mod: Moderation | None = None,
                 guard: Guard | None = None, members: Members | None = None, lives: Lives | None = None):
        """notify: async callable(text) for the boss on Telegram (a bad token, a missing switch)."""
        self.store, self.watcher, self.notify = store, watcher, notify
        self.replies = replies or Replies()
        self.giveaways = giveaways
        self.corner = corner
        self.settings = settings
        self.mod = mod
        self.guard = guard
        self.members = members
        self.lives = lives
        self.want_members = True   # dropped if the Server Members Intent switch is off
        self.timers: list[asyncio.Task] = []
        self.client: _Client | None = None
        self.task: asyncio.Task | None = None

    # ---- on/off -------------------------------------------------------------------------------------
    def connected(self) -> bool:
        return self.store.get() is not None

    def running(self) -> bool:
        return self.task is not None and not self.task.done()

    async def reconnect(self) -> bool:
        """Go online again with the saved token (after fixing a switch on Discord's side). False: no token."""
        token = self.store.get()
        if not token:
            return False
        self.want_members = True   # try again with everything
        await self.connect(token)
        return True

    def status(self) -> str:
        c = self.client
        if c is None or self.task is None or self.task.done():
            return "not running right now. Check the Bot tab, then send /discord to try again"
        if not c.is_ready():
            return "connecting..."
        return f"online in {len(c.guilds)} server(s), quietly fixing link previews"

    async def connect(self, token: str) -> None:
        """Check the token with Discord, keep it, and go online. BadToken if Discord refuses it."""
        await self.stop()
        quiet_library()
        client = _Client(self)
        try:
            await client.login(token)
        except discord.LoginFailure:
            await client.close()
            raise BadToken() from None
        except Exception:
            await client.close()
            raise
        self.store.save(token)
        self.client = client
        self.task = asyncio.create_task(self._run(client), name="discord")

    async def start(self) -> None:
        """At start-up: go online if a token is saved (in the background, retrying if Discord can't be reached)."""
        if self.connected():
            self.task = asyncio.create_task(self._boot(), name="discord-boot")

    async def _boot(self) -> None:
        while True:
            token = self.store.get()
            if not token:
                return
            try:
                await self.connect(token)
                return
            except BadToken:
                log.warning("Discord: the saved token was refused")
                with contextlib.suppress(Exception):
                    await self.notify("🎮 Discord refused my token. Reset it on the Bot tab and send "
                                      "/discord token NEW-TOKEN")
                return
            except Exception:
                log.warning("Discord: couldn't connect, trying again in %d min", RETRY_S // 60)
                await asyncio.sleep(RETRY_S)

    async def _run(self, client: _Client) -> None:
        try:
            await client.connect(reconnect=True)
        except discord.PrivilegedIntentsRequired:
            if client.intents.members:   # maybe only the Members switch is off: carry on without it
                log.warning("Discord: the Server Members Intent switch is off, going on without it")
                self.want_members = False
                with contextlib.suppress(Exception):
                    await self.notify("🎮 Discord: the Server Members Intent switch is off, so welcome messages, "
                                      "the raid guard and corner rejoins are paused. Turn it on (Bot tab, Save "
                                      "Changes), then send /discord.")
                token = self.store.get()
                if token:
                    asyncio.create_task(self.connect(token), name="discord-again")
                return
            log.warning("Discord: the Message Content Intent switch is off")
            with contextlib.suppress(Exception):
                await self.notify("🎮 On Discord's Bot tab, turn on Message Content Intent and tap Save Changes. "
                                  "Then send /discord and I'll reconnect.")
        except asyncio.CancelledError:
            raise
        except Exception:
            log.exception("Discord: stopped")

    async def stop(self) -> None:
        client, task, timers = self.client, self.task, self.timers
        self.client = self.task = None
        self.timers = []
        for timer in timers:
            timer.cancel()
            with contextlib.suppress(asyncio.CancelledError, Exception):
                await timer
        if client is not None:
            with contextlib.suppress(Exception):
                await client.close()
        if task is not None and task is not asyncio.current_task():
            task.cancel()
            with contextlib.suppress(asyncio.CancelledError, Exception):
                await task

    async def disconnect(self) -> None:
        await self.stop()
        self.store.forget()

    # ---- the watcher --------------------------------------------------------------------------------
    async def on_message(self, message) -> None:
        if self.guard is not None and message.guild is not None and not message.author.bot:
            try:
                if await self.guard.on_message(message):
                    return   # a scam: deleted, nothing to fix
            except Exception:
                log.exception("Discord: scam guard failed")
        if message.author.bot or message.guild is None or "http" not in (message.content or ""):
            return
        try:
            fixes = await self.watcher.fixes(message.content)
        except Exception:
            log.exception("Discord: checking links failed")
            return
        if not fixes:
            return
        try:
            reply = await message.channel.send(reply_text(fixes, message.author.id),   # a plain message, not a reply
                                               allowed_mentions=discord.AllowedMentions.none())
        except discord.HTTPException:
            log.info("Discord: couldn't post a fix (missing permission?)")
            return
        self.replies.add(message.id, reply.id)
        try:
            await message.edit(suppress=True)   # hide the broken preview (needs Manage Messages)
        except discord.HTTPException:
            log.info("Discord: couldn't hide the original preview (missing Manage Messages?)")
        hosts = ", ".join(sorted({urlsplit(fixed).hostname or "?" for _, fixed in fixes}))
        log.info("Discord: fixed %d link(s) with %s", len(fixes), hosts)

    async def on_deleted(self, channel_id: int, message_id: int) -> None:
        reply_id = self.replies.pop(message_id)
        if reply_id is None or self.client is None:
            return
        with contextlib.suppress(discord.HTTPException):
            await self.client.get_partial_messageable(channel_id).get_partial_message(reply_id).delete()
