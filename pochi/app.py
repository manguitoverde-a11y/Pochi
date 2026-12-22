"""Wiring and startup only; no logic."""
from __future__ import annotations

import asyncio
import contextlib
import logging
import os
import sys
import time
from importlib import metadata
from pathlib import Path

from aiogram import Bot, Dispatcher
from aiogram.client.session.aiohttp import AiohttpSession
from aiogram.client.telegram import TelegramAPIServer

from .bot import (routes_admin, routes_basic, routes_big, routes_inline, routes_links, routes_media,
                  routes_settings, routes_users)
from .bot.buttons import Buttons
from .bot.blur import BlurOffers
from .bot.inline import InlinePicks
from .bot.pairing import Pairer
from .bot.prefs import Prefs
from .bot.sharing import Sharing
from .ai.ollama import Ollama
from .core.models import Job, new_job_id
from .bot.audio_button import AudioButton
from .findsubs import FindSubs
from .torrentinfo import file_list
from .opensubs import OpenSubs
from .seedr import Seedr
from .sources.torrent import folder_url
from .torrents import Torrents, torrent_key
from .ai.switch import AiSwitch
from .ai.writer import AiLines
from . import bigfiles as BF
from .bot.autodelete import Cleaner
from .bot.middleware import AccessMiddleware, ActivityMiddleware, CleanupMiddleware, PersonaMiddleware, SentMessages
from .bot.state import AppState
from .bot.status import AdminNotifier, ChatStatusReporter
from .bot.users import AccessList
from .config import (Settings, adopt_old_db, big_settings, config_path, legacy_layout, load_settings,
                     read_env_file, tidy_config_file)
from .install import take_install_marker
from .core.errors import display
from .text import messages as M
from .core.pipeline import Deps, Pipeline
from .core.queue import JobQueue
from .core.router import default_router
from .core.scratch import Scratch
from .delivery.aiogram_api import AiogramApi
from .engines.http import HttpClient
from .core.netguard import ensure_public, system_resolve
from .discord.probe import Health
from .discord.token import DiscordToken
from .discord.watcher import Watcher
from .engines.runner import SubprocessRunner
from .guards.cookies import COOKIE_SITES, expiring_soon, session_cookie_values
from .guards.instagram import InstagramGuard
from .guards.session import SessionState
from .logging import setup_logging
from .banner import cookie_line, ram_line, startup_lines
from .text.captions import set_custom_label
from .core.metrics import RETENTION_DAYS
from .core.backup import apply_pending_restore, send_backup
from .core.report import build_weekly, due_week_key
from .core.updater import tools_due, update_tools
from .guards.cookies import parse_cookie_file
from .storage.db import Database

log = logging.getLogger("pochi")
DAY = 24 * 3600


def _env(name: str, default: str) -> str:
    return os.environ.get("POCHI_" + name) or os.environ.get("VID_DOWN_" + name) or default


def load_env() -> dict[str, str]:
    path = config_path()
    tidied: list[str] = []
    try:
        tidied = tidy_config_file(path)
        if tidied:
            log.info("Config: using my own defaults for %s", ", ".join(tidied))
    except OSError as e:
        log.warning("Could not tidy the config file: %s", e)
    env: dict[str, str] = {}
    if path.exists():
        env.update(read_env_file(path))
    # the service loaded the old lines before they were tidied: drop those too
    env.update({k: v for k, v in os.environ.items() if k not in tidied})
    return env


def versions() -> dict[str, str]:
    out = {}
    for pkg in ("yt-dlp", "gallery-dl", "aiogram"):
        with contextlib.suppress(metadata.PackageNotFoundError):
            out[pkg] = metadata.version(pkg)
    return out


async def daily(settings: Settings, db: Database, notifier: AdminNotifier, stop: asyncio.Event) -> None:
    await asyncio.sleep(60)
    while not stop.is_set():
        now = time.time()
        try:
            soon = expiring_soon({s: settings.cookie_path(s) for s in COOKIE_SITES}, now,
                                 settings.cookie_warn_days * DAY)
            for site, exp in soon:
                days = (exp - now) / DAY
                when = "has expired" if days <= 0 else f"expires in {max(1, int(days))} day(s)"
                await notifier.admin(f"🍪 The {display(site)} session cookie {when}. "
                                     f"Send a fresh cookies.txt with /cookies.")
            await db.errors_prune(now - 14 * DAY)
            await db.shares_prune(now - 7 * DAY)
            await db.budget_prune("instagram", now - 2 * DAY)
            await db.metrics_prune(now - RETENTION_DAYS * DAY)
        except Exception:
            log.exception("daily maintenance failed")
        with contextlib.suppress(asyncio.TimeoutError):
            await asyncio.wait_for(stop.wait(), timeout=DAY)


async def nightly_tools(settings: Settings, db: Database, queue, runner, notifier: AdminNotifier,
                        stop: asyncio.Event, cleaner: Cleaner | None = None) -> None:
    """4:30-6:00 every night, while nothing is downloading: refresh yt-dlp, gallery-dl and streamlink.
    No restart needed - each download starts them fresh. The boss hears only when something changed."""
    while not stop.is_set():
        with contextlib.suppress(asyncio.TimeoutError):
            await asyncio.wait_for(stop.wait(), timeout=300)
        try:
            today = tools_due(time.time(), await db.kv_get("tools_day"))
            if not today or await queue.counts() != (0, 0):
                continue
            await db.kv_set("tools_day", today)
            updated = await update_tools(runner, Path(sys.executable))
            if updated:
                log.info("Download tools updated: %s", ", ".join(updated))
                mid = await notifier.admin("🔧 Updated overnight: " + " · ".join(updated))
                if cleaner is not None:   # update notices are tidied away like everything else
                    await cleaner.later(settings.admin_id, mid)
        except Exception:
            log.exception("nightly tool update failed")


async def weekly(settings: Settings, db: Database, notifier: AdminNotifier, api, stop: asyncio.Event) -> None:
    """Sunday 8 pm: Pochi's week in numbers, to the boss (once per week, even across restarts)."""
    while not stop.is_set():
        with contextlib.suppress(asyncio.TimeoutError):
            await asyncio.wait_for(stop.wait(), timeout=60)
        now = time.time()
        key = due_week_key(now)
        try:
            if key and await db.kv_get("weekly_sent") != key:
                await db.kv_set("weekly_sent", key)
                await notifier.admin(await build_weekly(settings, db, now))
                await send_backup(db, api, settings.admin_id, now)   # the weekly backup rides along
                log.info("Weekly report and backup sent (%s)", key)
        except Exception:
            log.exception("weekly report failed")


async def amain() -> None:
    settings = load_settings(load_env())
    redactor = setup_logging([settings.bot_token], _env("LOG_LEVEL", "INFO"),
                             _env("LOG_STYLE", "simple").strip().lower())
    for site in COOKIE_SITES:
        redactor.add(session_cookie_values(settings.cookie_path(site)))
    log.info("Pochi starting")
    if adopt_old_db(settings.data_dir):
        log.info("Renamed the database to pochi.db (it was vid-down.db)")
    old_setup = legacy_layout(config_path(), Path(__file__).resolve().parent.parent)
    if old_setup:
        log.warning("Still set up under the old vid-down name: run the installer once on the Pi to move "
                    "everything to pochi")
    restored = apply_pending_restore(settings.db_path)   # a backup the boss chose to restore
    if restored:
        log.info("Backup restored; the replaced data is kept as %s", restored.name)
    db = await Database.open(settings.db_path)
    await M.load_language(db)   # 🌐 the language the boss picked (English until switched), before anything is sent
    keys = BF.keys_from(config_path())
    if keys:
        redactor.add([keys[1]])
    server = BF.server_for(SubprocessRunner(), settings.data_dir, config_path())
    server.ping = lambda: ping_local(settings.bot_token)
    start = await BF.big_startup(db, server)     # 🚀 big files: which Telegram server to talk to
    if start.wait_s:
        log.info("Big files off: Telegram asks for a %d min pause before the cloud server takes Pochi back",
                 round(start.wait_s / 60) or 1)
        await asyncio.sleep(start.wait_s)
    if start.local:
        settings = big_settings(settings)
        removed = server.tidy()
        log.info("Big files on: using Pochi's own Telegram server (up to 2 GB)%s",
                 f", tidied {removed} old file(s)" if removed else "")
        session = AiohttpSession(api=TelegramAPIServer.from_base(BF.LOCAL_URL, is_local=True),
                                 timeout=settings.timeout_send_s)
    else:
        session = AiohttpSession(timeout=settings.timeout_send_s)  # regular cloud Bot API
    bot = Bot(settings.bot_token, session=session)
    api = AiogramApi(bot, local=start.local)
    sessions = SessionState(db)
    ig_guard = InstagramGuard(db, sessions, settings)
    from .guards.reddit import RedditLine
    reddit_line = RedditLine(sessions, db)   # 🟧 Reddit links wait out a pause instead of failing
    queue = JobQueue(db)
    seedr = Seedr(settings.secrets_dir / "seedr.json")   # 🏴‍☠️ torrents run on Seedr, never from the home IP
    opensubs = OpenSubs(settings.secrets_dir / "opensubtitles.json")   # 💬 Find subtitles
    redactor.add(opensubs.secrets())
    if seedr.token():
        redactor.add([seedr.token()])
    source_router = default_router(seedr)
    discord_token = DiscordToken(settings.secrets_dir / "discord.json")   # 🎮 the silent link fixer
    if discord_token.get():
        redactor.add([discord_token.get()])
    scratch = Scratch(settings.ram_scratch, settings.overflow_dir, settings.ram_margin_bytes)
    cleaner = Cleaner(db, api, settings.cleanup_after_s)   # commands, replies, failures and update notices vanish
    bot.session.middleware(SentMessages())
    status = ChatStatusReporter(api, cleaner=cleaner)
    notifier = AdminNotifier(api, settings.admin_id, cleaner=cleaner)
    ai_engine = Ollama()   # 🧠 experimental, off until the boss turns it on

    async def tell_boss(text: str) -> None:
        with contextlib.suppress(Exception):
            await notifier.passing(text)   # AI notes vanish after a minute like everything else
    ai_switch = AiSwitch(db, ai_engine, AiLines(ai_engine, store=db), notify=tell_boss)
    big = BF.BigFiles(db, server, config_path(), log_out=bot.log_out, restart=lambda: app.request_restart(),
                      notify=tell_boss, local=start.local)
    deps = Deps(db=db, queue=queue, router=source_router, runner=SubprocessRunner(), http=HttpClient(),
                ig_guard=ig_guard, reddit_line=reddit_line, sessions=sessions, api=api, status=status, notifier=notifier,
                scratch=scratch, settings=settings)
    deps.prefs = Prefs(db)
    status.link_mode = deps.prefs.link_mode   # 🧱 a failed link: tucked in the note, gone from the chat
    buttons = Buttons(db, api)   # 🔘 every button under a download: stays, or goes after a while (saved)
    cleaner.buttons = buttons
    deps.buttons, deps.cleaner = buttons, cleaner
    deps.sharing = Sharing(db, api, settings.admin_id, cleaner=cleaner)
    deps.blur = BlurOffers(api, buttons=buttons)
    pipeline = Pipeline(deps)

    if not settings.ram_scratch.is_dir():
        log.warning("RAM scratch %s missing; using %s", settings.ram_scratch, settings.overflow_dir)
    elif not os.access(settings.ram_scratch, os.W_OK):
        log.warning("RAM scratch %s exists but is not writable by this user; using %s. "
                    "Run install.sh again to fix it.", settings.ram_scratch, settings.overflow_dir)
    scratch.wipe_leftovers()
    recovery = await queue.recover()
    for job in recovery.failed:
        with contextlib.suppress(Exception):
            with M.speaking(await deps.prefs.persona(job.user_id)):
                await status.failed(job, M.INTERRUPTED)
    for job in recovery.resumed:   # tell them their link wasn't forgotten
        with contextlib.suppress(Exception):
            with M.speaking(await deps.prefs.persona(job.user_id)):
                if job.status_message_id:
                    await api.edit_text(job.chat_id, job.status_message_id, M.RESUMED)
    if recovery.resumed or recovery.failed:
        log.info("After the restart: %d job(s) picked back up, %d given up", len(recovery.resumed),
                 len(recovery.failed))
    for site in COOKIE_SITES:
        if not settings.cookie_path(site).exists():
            with contextlib.suppress(Exception):
                await notifier.admin(f"ℹ️ No {display(site)} cookie file found - {display(site)} runs without "
                                     f"cookies until you send one with /cookies.")

    dp = Dispatcher()
    dp.update.outer_middleware(ActivityMiddleware(ai_switch.lines.poke))   # 🧠 busy: the AI writer waits
    access = AccessList(settings, db)
    await access.load()
    dp.message.outer_middleware(AccessMiddleware(access, cleaner))
    dp.message.middleware(CleanupMiddleware(cleaner))
    dp.callback_query.middleware(CleanupMiddleware(cleaner))
    dp.message.middleware(PersonaMiddleware(deps.prefs))          # reply in each person's personality
    dp.callback_query.middleware(PersonaMiddleware(deps.prefs))
    dp.include_routers(routes_basic.router, routes_admin.router, routes_users.router, routes_settings.router,
                       routes_big.router, routes_inline.router, routes_media.router, routes_links.router)
    app = AppState(settings=settings, db=db, queue=queue, source_router=source_router, ig_guard=ig_guard, reddit_line=reddit_line,
                   sessions=sessions, api=api, versions=versions(), redactor=redactor,
                   access=access, prefs=deps.prefs, sharing=deps.sharing, runner=deps.runner,
                   pairer=Pairer(), live_stops=pipeline.live_stops, ai=ai_switch, big=big, cleaner=cleaner,
                   inline=InlinePicks(), blur=deps.blur, seedr=seedr, buttons=deps.buttons)

    async def torrent_payload(entry: dict, folder_id: int, files: list) -> dict:
        style, lang = await deps.prefs.sub_style(entry["user"]), await deps.prefs.sub_lang(entry["user"])
        payload = {"url": folder_url(folder_id), "files": files, "sub_style": style, "sub_lang": lang}
        if entry.get("names") and entry.get("hash"):   # ♻️ remembered by torrent + files + subtitle setting
            payload["cache_key"] = torrent_key(entry["hash"], entry["names"], style, lang)
        return payload

    async def torrent_enqueue(entry: dict, payload: dict) -> None:
        job = Job(id=new_job_id(), user_id=entry["user"], chat_id=entry["chat"], message_id=entry["message"],
                  kind="link", payload=payload, site="torrent")
        job.status_message_id = entry["status"]
        await queue.enqueue(job)

    async def torrent_job(entry: dict, folder_id: int, files: list) -> None:   # 🏴‍☠️ done at Seedr: its own line
        await torrent_enqueue(entry, await torrent_payload(entry, folder_id, files))

    async def torrent_cached(entry: dict, names: list):   # ♻️ sent before: Telegram's copy, no Seedr
        payload = await torrent_payload(entry, 0, [])
        if not settings.cache_enabled or not await db.cache_get(payload["cache_key"]):
            return None
        return lambda: torrent_enqueue(entry, payload)
    app.torrents = Torrents(seedr, db, api, torrent_job, cap=lambda: settings.max_fetch_bytes, cleaner=cleaner)
    app.torrents.lang_for = deps.prefs.sub_lang   # 💬 subtitles in their language come ticked
    app.torrents.list_files = file_list          # 📋 pick files before Seedr downloads anything
    app.torrents.cached = torrent_cached         # ♻️ the same torrent again: straight from Telegram's copy
    deps.audio = app.audio = AudioButton(db, api, queue)   # 🎧 Just the audio under YouTube videos

    async def burn_found(*, chat_id, user_id, video_message_id, file_id, subs_text, status_message_id,
                         video_name="", lang=None, caption=""):
        job = Job(id=new_job_id(), user_id=user_id, chat_id=chat_id, message_id=video_message_id, kind="subs",
                  site="local", payload={"file_id": file_id, "subs_text": subs_text, "subs_ext": ".srt",
                                         "offset": 0, "keep_message": True, "video_name": video_name, "lang": lang,
                                         "base_caption": caption,
                                         "sub_style": await deps.prefs.sub_style(user_id)})
        job.status_message_id = status_message_id
        await queue.enqueue(job)
    app.opensubs = opensubs
    app.findsubs = deps.findsubs = FindSubs(db, api, opensubs, burn_found, cleaner=cleaner,
                                                  boss_id=settings.admin_id)
    await app.torrents.load()

    def request_restart() -> None:   # /update: stop cleanly, then exit with RESTART_CODE so systemd restarts us
        RESTART["wanted"] = True
        asyncio.get_running_loop().create_task(dp.stop_polling())
    app.request_restart = request_restart

    try:
        me = await bot.get_me()
        now = time.time()
        cookies = []
        for site in COOKIE_SITES:
            path = settings.cookie_path(site)
            expires = None
            with contextlib.suppress(Exception):
                expires = parse_cookie_file(path.read_bytes()).session_expires
            cookies.append(cookie_line(display(site), expires, path.exists(), now))
        ram_ok = settings.ram_scratch.is_dir() and os.access(settings.ram_scratch, os.W_OK)
        channel = await deps.sharing.channel()
        for line in startup_lines(f"@{me.username}", len(settings.allowed_user_ids | set(access.added)),
                                  cookies, ram_line(settings.ram_scratch, settings.overflow_dir, ram_ok),
                                  channel[1] if channel else None):
            log.info("%s", line)
        await apply_identity(bot, settings.admin_id)
        app.on_language = lambda lang: apply_identity(bot, settings.admin_id)   # 🌐 her profile follows
        for key, value in (await db.kv_prefix("label:")).items():   # the boss's /label captions
            emoji, _, name = value.partition("|")
            set_custom_label(key.removeprefix("label:"), emoji, name)
        if restored:
            with contextlib.suppress(Exception):
                await cleaner.later(settings.admin_id, await api.send_text(
                    settings.admin_id, f"✅ Backup restored! The data it replaced is saved on the Pi as "
                                       f"{restored.name}, just in case."))
        if take_install_marker(config_path()):
            with contextlib.suppress(Exception):
                await api.send_text(settings.admin_id, "✅ I'm set up and running! 💕\n\n"
                                    "Moving from another Pi? Send me your latest /backup file and tap ✅ Restore.\n"
                                    "Then send your cookies.txt files (Instagram, X, Reddit) as documents.")
        if start.news:   # 🚀 big files just switched (or couldn't)
            with contextlib.suppress(Exception):
                if start.news in ("failed", "missing"):
                    await notifier.admin(BF.NEWS[start.news])
                else:
                    await notifier.passing(BF.NEWS[start.news])
        if old_setup and await db.kv_get("rename_told") != "1":   # once: finish the move to the new name
            with contextlib.suppress(Exception):
                await notifier.admin("🌸 I'm called Pochi everywhere now! To finish the move on the Pi "
                                     "(folders and service), run the installer once:\n\n"
                                     "curl -sSL https://raw.githubusercontent.com/manguitoverde-a11y/Pochi/"
                                     "main/install.sh | bash\n\n"
                                     "It keeps your token, friends, stats and cookies.")
                await db.kv_set("rename_told", "1")
        notice = await db.kv_get("restart_notice")
        if notice:
            await db.kv_set("restart_notice", "")
            with contextlib.suppress(Exception):
                await cleaner.later(int(notice), await api.send_text(int(notice), "✅ Back online with the new version."))
    except Exception:
        log.exception("Could not reach Telegram at startup (will keep retrying)")
    stop = asyncio.Event()
    worker = asyncio.create_task(pipeline.worker_loop(stop), name="worker")
    live_worker = asyncio.create_task(pipeline.worker_loop(stop, lane="live"), name="live-worker")
    torrent_worker = asyncio.create_task(pipeline.worker_loop(stop, lane="torrent"), name="torrent-worker")
    etas = asyncio.create_task(pipeline.eta_loop(stop), name="instagram-eta")
    maint = asyncio.create_task(daily(settings, db, notifier, stop), name="daily")
    report = asyncio.create_task(weekly(settings, db, notifier, api, stop), name="weekly")
    tools = asyncio.create_task(nightly_tools(settings, db, queue, deps.runner, notifier, stop, cleaner), name="tools")
    tidier = asyncio.create_task(cleaner.loop(stop), name="cleanup")
    pipeline.after_job = ai_switch.lines.poke   # 🧠 the AI writes only when Pochi is idle
    ai_writer = asyncio.create_task(
        ai_switch.lines.loop(stop, busy=lambda: pipeline.active > 0 or pipeline.heavy.locked()), name="ai")
    torrent_watch = asyncio.create_task(app.torrents.loop(stop), name="torrents")
    with contextlib.suppress(Exception):
        await ai_switch.restore()   # 🧠 back on if the boss left it on
    app.discord = make_discord(discord_token, tell_boss, db, deps.runner)
    if app.discord is not None:
        await app.discord.start()   # in the background: Discord trouble never holds up Telegram
    try:
        await dp.start_polling(bot, app=app, allowed_updates=dp.resolve_used_update_types())
    finally:
        log.info("Shutting down...")
        stop.set()
        queue.wakeup.set()
        tasks = (worker, live_worker, torrent_worker, etas, maint, report, tools, tidier, ai_writer, torrent_watch)
        for t in tasks:
            t.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
        if app.discord is not None:
            with contextlib.suppress(Exception):
                await app.discord.stop()
        await db.close()
        await bot.session.close()


def make_discord(token: DiscordToken, notify, db, runner=None):
    """🎮 The Discord front door, or None if discord.py isn't installed yet (the next /update installs it)."""
    try:
        from .discord.client import DiscordFront
        from .discord.giveaway_glue import Giveaways
        from .discord.giveaways import GiveawayStore
        from .discord.corner import CornerStore
        from .discord.corner_glue import Corner
        from .discord.modlog import SettingsStore
        from .discord.modlog_glue import Logger
        from .discord.mod_glue import Moderation
        from .discord.guard_glue import Guard
        from .discord.members_glue import Members
        from .discord.lives import LiveStore
        from .discord.lives_glue import Lives
        from .discord.moderation import WarnStore
    except ImportError:
        log.info("Discord: not available yet (discord.py isn't installed)")
        return None
    watcher = Watcher(HttpClient(), Health(), check=lambda url: ensure_public(url, system_resolve))
    settings = SettingsStore(db)
    logger = Logger(settings)
    corner = Corner(CornerStore(db), logger=logger)
    return DiscordFront(token, watcher, notify, giveaways=Giveaways(GiveawayStore(db)), corner=corner,
                        settings=settings, mod=Moderation(WarnStore(db), logger, corner=corner),
                        guard=Guard(logger, corner), members=Members(settings, logger, corner=corner),
                        lives=Lives(LiveStore(db), runner) if runner is not None else None)


async def ping_local(token: str) -> bool:
    """🚀 Is Pochi's own Telegram server up and logged in?"""
    import aiohttp
    async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=5)) as s:
        async with s.get(f"{BF.LOCAL_URL}/bot{token}/getMe") as r:
            data = await r.json(content_type=None)
            return bool(data.get("ok"))


RESTART = {"wanted": False}
RESTART_CODE = 75   # non-zero, so the service's Restart=on-failure starts the new version


async def apply_identity(bot: Bot, admin_id: int) -> None:
    """Pochi's name, bio, description and '/' menus (bot/identity.py). Only changed text is sent:
    Telegram rate-limits renames, and this runs on every start."""
    from aiogram.types import BotCommand, BotCommandScopeChat, BotCommandScopeDefault
    from .bot import identity as I
    try:
        if (await bot.get_my_name()).name != I.NAME:
            await bot.set_my_name(name=I.NAME)
        if (await bot.get_my_short_description()).short_description != I.SHORT_DESCRIPTION:
            await bot.set_my_short_description(short_description=I.SHORT_DESCRIPTION)
        if (await bot.get_my_description()).description != I.DESCRIPTION:
            await bot.set_my_description(description=I.DESCRIPTION)
        await bot.set_my_commands([BotCommand(command=c, description=d) for c, d in I.USER_COMMANDS],
                                  scope=BotCommandScopeDefault())
        await bot.set_my_commands([BotCommand(command=c, description=d) for c, d in I.ADMIN_COMMANDS],
                                  scope=BotCommandScopeChat(chat_id=admin_id))
        log.info("Profile and command menus are up to date")
    except Exception as e:   # never block startup over cosmetics (e.g. rename rate limit)
        log.warning("Could not update the bot profile/menus: %s", e)


def main() -> None:
    try:
        asyncio.run(amain())
    except KeyboardInterrupt:
        pass  # Ctrl+C: a running job stays queued and reruns on the next start
    if RESTART["wanted"]:
        logging.getLogger("pochi").info("Restarting with the new version...")
        sys.exit(RESTART_CODE)
    logging.getLogger("pochi").info("Stopped")
