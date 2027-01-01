"""/cookies (admin) and /status."""
from __future__ import annotations

import asyncio
import contextlib
import logging
import re
import sys
import tempfile
import time
from pathlib import Path

from aiogram import F, Router
from aiogram.filters import Command, CommandObject
from aiogram.types import BufferedInputFile, CallbackQuery, Message

from .. import browsers
from ..opensubs import CONSUMERS_PAGE
from ..opensubs import SubsError as OpenSubsError
from ..seedr import TOKENS_PAGE, NotConnected, SeedrError, parse_token
from ..core.errors import human_size
from ..guards.cookies import CookieFileError, install_cookie_file, parse_cookie_file, session_cookie_values
from ..core.errors import display
from ..core.metrics import RETENTION_DAYS, format_perf, format_site_perf, new_sites, site_key, summarize
from ..core.backup import backup_summary, send_backup, stage_restore, validate_backup
from ..core.report import build_weekly
from ..core.updater import self_update, update_reply, update_when_idle
from ..text.captions import set_custom_label
from ..text import messages as M
from ..ai import bakeoff
from ..ai.switch import DEFAULT_MODEL, MISSING, NotEnoughSpace, judge_view, models_view, short_model, valid_model
from ..ai.writer import phrases_text, phrases_view
from .access import is_admin
from . import phrases
from .autodelete import keep, tidy
from ..delivery.aiogram_api import keyboard
from .info import find_people, format_info, people, people_buttons
from .parsing import parse_label, parse_media_command
from .v1_import import MAX_BYTES as V1_MAX_BYTES, V1ImportError, import_summary, parse_v1_stats
from .state import AppState
from .status import StatusSnapshot, format_status

log = logging.getLogger(__name__)
router = Router(name="admin")
MAX_COOKIE_BYTES = 1024 * 1024
CANDIDATE = "restore-candidate.db"   # a backup the boss sent, waiting for ✅ Restore
REPO = Path(__file__).resolve().parents[2]   # the folder that holds pochi/ and .git
COOKIES_HELP = ("Send your cookies.txt (Netscape format, exported while logged in) as a document, "
                "with /cookies as the caption or on its own.")


def _is_cookie_doc(m: Message) -> bool:
    d = m.document
    return bool(d) and (d.file_name or "").lower().endswith(".txt") and parse_media_command(m.caption) is None


async def _install(message: Message, app: AppState) -> None:
    doc = message.document
    if doc.file_size and doc.file_size > MAX_COOKIE_BYTES:
        await message.answer("That file is too big to be a cookies.txt.")
        return
    app.settings.secrets_dir.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=app.settings.secrets_dir) as tmp:
        path = await app.api.download_file(doc.file_id, Path(tmp) / "upload.txt")
        data = await asyncio.to_thread(path.read_bytes)
    try:
        info = parse_cookie_file(data)
    except CookieFileError as e:
        await message.answer(e.message)
        return
    path = await asyncio.to_thread(install_cookie_file, data, info, app.settings.secrets_dir)
    if app.redactor is not None:
        app.redactor.add(session_cookie_values(path))
    await app.sessions.clear(info.site)
    browsers.forget(path)   # new cookies may come from another browser: ask again
    exp = time.strftime("%Y-%m-%d", time.localtime(info.session_expires)) if info.session_expires else "unknown"
    await message.answer(f"✅ {display(info.site)} cookies updated (session expires {exp}).")
    text, rows = browsers.question(info.site, display(info.site))
    await message.answer(text, reply_markup=keyboard(rows))
    await app.api.delete(message.chat.id, message.message_id)
    log.info("%s cookies replaced by admin", info.site)


@router.callback_query(F.data.startswith("ckb:"))
async def cookie_browser(cb: CallbackQuery, app: AppState) -> None:
    """🍪 The boss says which browser the cookies came from; downloads for that site look like it."""
    picked = browsers.parse_button(cb.data)
    if picked is None or not is_admin(cb.from_user.id, app.settings):
        await cb.answer()
        return
    site, key = picked
    cookies = app.settings.cookie_path(site)
    if not cookies.exists():
        await cb.answer("Those cookies are gone, send them again with /cookies.", show_alert=True)
        return
    await asyncio.to_thread(browsers.save_choice, cookies, key)
    log.info("%s cookies: browser set to %s", site, key)
    await cb.message.edit_text(browsers.chosen_text(display(site), key))
    await cb.answer()


_UPDATES: set = set()   # the background "update when the download is done" task


@router.message(Command("update"))
async def update_cmd(message: Message, app: AppState) -> None:
    """Update now, or (while a download runs) as soon as it's done: nothing new starts meanwhile,
    people waiting in line are told, and their links continue after the restart."""
    if not is_admin(message.from_user.id, app.settings):
        await message.answer(M.NO_LINK)
        return
    if app.queue.paused or app.queue.hold_slow or _UPDATES:
        await message.answer("⏳ An update is already next in line: it runs as soon as the current work is done.")
        return
    chat = message.chat.id
    _, running = await app.queue.counts()

    async def say(text: str) -> None:
        mid = await app.api.send_text(chat, text)
        if app.cleaner is not None:
            await app.cleaner.later(chat, mid)

    async def update() -> bool:
        await say("🔍 Checking GitHub for updates…")
        result = await self_update(app.runner, REPO, Path(sys.executable))
        await say(update_reply(result))
        if not (result.restart and app.request_restart is not None):
            return False
        for job in await app.queue.waiting():   # their links are safe: tell them before the restart
            if job.status_message_id:
                with contextlib.suppress(Exception):
                    with M.speaking(await app.prefs.persona(job.user_id)):
                        await app.api.edit_text(job.chat_id, job.status_message_id, M.UPDATING)
        await app.db.kv_set("restart_notice", str(chat))
        app.request_restart()
        return True

    if not running:
        await update_when_idle(app.queue, update)
        return
    if await app.queue.running_slow():
        await say("⏳ A torrent or subtitle burn is still going (those take a while). I'll update right after "
                  "it. Other links keep working meanwhile.")
    else:
        await say(f"⏳ {running} download{'s' if running > 1 else ''} still going. I'll update as soon as "
                  f"{'they finish' if running > 1 else 'it finishes'} (seconds, usually).")

    async def later() -> None:
        try:
            await update_when_idle(app.queue, update)   # next in line: it never gives up
        except Exception:
            log.exception("waiting update failed")
            app.queue.paused = app.queue.hold_slow = False
    task = asyncio.create_task(later(), name="update-when-idle")
    _UPDATES.add(task)
    task.add_done_callback(_UPDATES.discard)


PFP_USAGE = ("🖼️ To change my profile picture, send /pfp with a video or photo (in its caption), or reply /pfp "
             "to one.\nVideos become a 10 s loop: the first 5 s forward, then backward, cropped to a square.")
PFP_WORKING = "🎬 making my new look… (a few seconds)"
PFP_DONE = "✓ new look!! here's my loop 💕"
PFP_DONE_PHOTO = "✓ new look!! 💕"
PFP_FAILED = "⚠️ couldn't change my picture: {why}"


@router.message(Command("pfp"))
async def pfp_cmd(message: Message, app: AppState) -> None:
    """🖼️ Boss only: a video (→ a seamless boomerang loop) or a photo becomes Pochi's profile picture."""
    if not is_admin(message.from_user.id, app.settings):
        await message.answer(M.NO_LINK)
        return
    from ..core.models import MediaItem
    from ..processors.avatar import make_avatar
    from .routes_media import video_of
    target = next((m for m in (message, message.reply_to_message) if m is not None and (video_of(m) or m.photo)),
                  None)
    if target is None:
        await message.answer(PFP_USAGE)
        return
    note = await message.answer(PFP_WORKING)
    animated = video_of(target) is not None
    try:
        if animated:
            file_id, size = video_of(target)
            if size and size > app.settings.max_download_bytes:
                raise ValueError(f"that video is over {round(app.settings.max_download_bytes / 1e6)} MB")
        else:
            file_id = target.photo[-1].file_id
        with tempfile.TemporaryDirectory(prefix="pochi-pfp-") as d:
            src = Path(d) / ("in.mp4" if animated else "in.jpg")
            await app.api.download_file(file_id, src)
            out = await make_avatar(app.runner, src, Path(d), animated=animated)
            await app.api.set_profile_photo(out, animated=animated)
            log.info("Profile picture changed by the boss (%s)", "video loop" if animated else "photo")
            if animated:   # show the boss the finished loop
                await app.api.send_one(message.chat.id, MediaItem(out, "animation"), PFP_DONE)
            else:
                await message.answer(PFP_DONE_PHOTO)
    except Exception as e:
        log.warning("Profile picture change failed: %s", e)
        await message.answer(PFP_FAILED.format(why=str(e)[:120]))
    finally:
        with contextlib.suppress(Exception):
            await app.api.delete(message.chat.id, note.message_id)


@router.message(Command("cookies"))
async def cookies_cmd(message: Message, app: AppState) -> None:
    if not is_admin(message.from_user.id, app.settings):
        return
    if message.document:
        await _install(message, app)
    else:
        await message.answer(COOKIES_HELP)


@router.message(F.document, _is_cookie_doc)
async def cookies_doc(message: Message, app: AppState) -> None:
    tidy()
    if not is_admin(message.from_user.id, app.settings):
        await message.answer(M.NO_LINK)
        return
    await _install(message, app)


def _is_json_doc(m: Message) -> bool:
    return bool(m.document) and (m.document.file_name or "").lower().endswith(".json")


@router.message(F.document, _is_json_doc)
async def v1_stats_doc(message: Message, app: AppState) -> None:
    """The boss sends an old-bot stats.json: those numbers are added to that person's /info."""
    tidy()
    if not is_admin(message.from_user.id, app.settings):
        await message.answer(M.NO_LINK)
        return
    doc = message.document
    if doc.file_size and doc.file_size > V1_MAX_BYTES:
        await message.answer("That file is too big to be a stats file.")
        return
    with tempfile.TemporaryDirectory() as tmp:
        path = await app.api.download_file(doc.file_id, Path(tmp) / "stats.json")
        data = await asyncio.to_thread(path.read_bytes)
    try:
        people_in_file = parse_v1_stats(data)
    except V1ImportError as e:
        await message.answer(f"❌ {e.message}")
        return
    for s in people_in_file:
        await app.db.v1_import(s)
    log.info("Imported old-bot stats for %d user(s)", len(people_in_file))
    await message.answer(import_summary(people_in_file, app.access.is_allowed))


@router.message(Command("perf"))
async def perf_cmd(message: Message, app: AppState, command: CommandObject) -> None:
    """The boss: how each site has been doing (7 days; '/perf 30' for 30; '/perf reddit' for one site up close)."""
    if not is_admin(message.from_user.id, app.settings):
        await message.answer(M.NO_LINK)
        return
    days, site = 7, None
    for word in (command.args or "").split():
        if word.isdigit() and int(word) > 0:
            days = min(int(word), RETENTION_DAYS)
        elif (key := site_key(word)) is not None:
            site = key
        else:
            await message.answer(f"📈 I don't know \"{word[:30]}\". Try /perf reddit, /perf insta, /perf edits or /perf 30.")
            return
    rows = await app.db.metrics_since(time.time() - days * 86400)
    if site:
        await message.answer(format_site_perf(site, rows, days))
    else:
        await message.answer(format_perf(summarize(rows), days, new_sites(rows), rows=rows))


@router.message(Command("backup"))
async def backup_cmd(message: Message, app: AppState) -> None:
    """The boss: a backup right now (one also comes every Sunday with the report)."""
    if not is_admin(message.from_user.id, app.settings):
        await message.answer(M.NO_LINK)
        return
    await send_backup(app.db, app.api, message.chat.id)


def _is_backup_doc(m: Message) -> bool:
    return bool(m.document) and (m.document.file_name or "").lower().endswith(".db")


@router.message(F.document, _is_backup_doc)
async def backup_doc(message: Message, app: AppState) -> None:
    """The boss sends a backup back: check it, then ask before restoring."""
    tidy()
    if not is_admin(message.from_user.id, app.settings):
        await message.answer(M.NO_LINK)
        return
    if message.document.file_size and message.document.file_size > 20_000_000:
        await message.answer("That file is too big for me to download (Telegram's limit for bots is 20 MB).")
        return
    candidate = app.settings.db_path.with_name(CANDIDATE)
    await app.api.download_file(message.document.file_id, candidate)
    problem = validate_backup(candidate)
    if problem:
        candidate.unlink(missing_ok=True)
        await message.answer(f"❌ {problem}")
        return
    await message.answer(f"🗄️ This backup has {backup_summary(candidate)}.\n\nRestore it? Pochi restarts, and "
                         f"today's data is kept as a safety copy on the Pi.",
                         reply_markup=keyboard([[("✅ Restore", "restore:yes"), ("Cancel", "restore:no")]]))


@router.callback_query(F.data.in_({"restore:yes", "restore:no"}))
async def restore_answer(cb: CallbackQuery, app: AppState) -> None:
    if not is_admin(cb.from_user.id, app.settings):
        await cb.answer()
        return
    candidate = app.settings.db_path.with_name(CANDIDATE)
    if cb.data == "restore:no" or not candidate.exists():
        candidate.unlink(missing_ok=True)
        await cb.message.edit_text("OK, nothing changed.")
        await cb.answer()
        return
    queued, running = await app.queue.counts()
    if queued or running:
        await cb.answer(f"{queued + running} download(s) still going. Try again when they finish.", show_alert=True)
        return
    stage_restore(candidate, app.settings.db_path)
    candidate.unlink(missing_ok=True)
    await cb.message.edit_text("🔄 Restoring… I'll be back in about 15 seconds.")
    await cb.answer()
    await app.db.kv_set("restart_notice", str(cb.message.chat.id))
    if app.request_restart is not None:
        app.request_restart()


@router.message(Command("aimodel"))
async def aimodel_cmd(message: Message, app: AppState, command: CommandObject) -> None:
    """The boss: the 🧠 models on the Pi (use one, delete one), and try another (/aimodel <name>)."""
    if not is_admin(message.from_user.id, app.settings) or app.ai is None:
        await message.answer(M.NO_LINK)
        return
    arg = (command.args or "").strip()
    if not arg:
        text, rows = await models_view(app.ai)
        await message.answer(text, reply_markup=keyboard(rows) if rows else None)
        return
    if arg.lower() != "default" and not valid_model(arg):
        await message.answer("🧠 That doesn't look like a model name. Example: /aimodel llama3.2:3b")
        return
    name = DEFAULT_MODEL if arg.lower() == "default" else arg
    try:
        place = await app.ai.add_model(name)
    except NotEnoughSpace as e:
        await message.answer(f"🧠 Not enough room on the SD card ({human_size(e.free)} free, about 4 GB needed). "
                             "Delete a model in /aimodel first.")
        return
    if place == 0:
        await message.answer(f"🧠 {short_model(name)} is already on the Pi. Tap ✅ Use in /aimodel to switch to it.")
    else:
        await message.answer(f"⬇️ Downloading {short_model(name)} (#{place} in line). I'll tell you when it's ready. "
                             f"Until then {short_model(app.ai.engine.model)} stays in use.")


@router.callback_query(F.data.startswith("aim:"))
async def aimodel_tap(cb: CallbackQuery, app: AppState) -> None:
    """✅ Use / 🗑 under /aimodel."""
    if not is_admin(cb.from_user.id, app.settings) or app.ai is None:
        await cb.answer()
        return
    _, action, index = (cb.data.split(":") + ["", ""])[:3]
    if action == "ref":   # 🔄 how far the downloads are
        text, rows = await models_view(app.ai)
        with contextlib.suppress(Exception):
            await cb.message.edit_text(text, reply_markup=keyboard(rows) if rows else None)
        await cb.answer()
        return
    kept = await app.ai.kept()
    if not index.isdigit() or int(index) >= len(kept):
        await cb.answer(M.OLD_BUTTON)
        return
    name = kept[int(index)]
    if action == "use":
        try:
            await app.ai.set_model(name)
        except LookupError:
            await cb.answer("⏳ That one isn't downloaded yet.", show_alert=True)
            return
        await cb.answer(f"✅ Now using {short_model(name)}")
    elif action == "del":
        ok = await app.ai.remove_model(name)
        await cb.answer(f"🗑 {short_model(name)} deleted" if ok else "That one is in use.")
    text, rows = await models_view(app.ai)
    with contextlib.suppress(Exception):
        await cb.message.edit_text(text, reply_markup=keyboard(rows) if rows else None)


@router.message(Command("aijudge"))
async def aijudge_cmd(message: Message, app: AppState) -> None:
    """⚖️ The boss: who judges /aitest's lines (or no judge)."""
    if not is_admin(message.from_user.id, app.settings) or app.ai is None:
        await message.answer(M.NO_LINK)
        return
    text, rows = await judge_view(app.ai)
    await message.answer(text, reply_markup=keyboard(rows))


@router.callback_query(F.data.startswith("aij:"))
async def aijudge_tap(cb: CallbackQuery, app: AppState) -> None:
    if not is_admin(cb.from_user.id, app.settings) or app.ai is None:
        await cb.answer()
        return
    choice = cb.data.split(":", 1)[1]
    if choice == "use":
        await app.ai.set_judge("use")
    elif choice == "off":
        await app.ai.set_judge("off")
    elif choice.isdigit() and int(choice) < len(models := await app.ai.ready_models()):
        await app.ai.set_judge(models[int(choice)])
    else:
        await cb.answer(M.OLD_BUTTON)
        return
    text, rows = await judge_view(app.ai)
    with contextlib.suppress(Exception):
        await cb.message.edit_text(text, reply_markup=keyboard(rows))
    await cb.answer("⚖️ Saved")


@router.message(Command("aitest"))
async def aitest_cmd(message: Message, app: AppState) -> None:
    """🧪 The boss: every model on the Pi writes the same lines (English and Spanish), side by side."""
    if not is_admin(message.from_user.id, app.settings) or app.ai is None:
        await message.answer(M.NO_LINK)
        return
    if app.ai.testing:
        await message.answer("🧪 A test is already running. The results come here when it's done.")
        return
    if not await app.ai.engine.available():
        await message.answer(MISSING)
        return
    models, lang = await app.ai.ready_models(), await bakeoff.test_lang(app.db)
    await bakeoff.forget_pick(app.db)   # fresh ticks: the models never tested
    text, rows = bakeoff.picker(models, await bakeoff.history(app.db, lang), None, lang)
    await message.answer(text, reply_markup=keyboard(rows))


@router.callback_query(F.data.startswith("aip:"))
async def aitest_pick(cb: CallbackQuery, app: AppState) -> None:
    """☑ / ▶️ Test / 🏆 Scores under /aitest."""
    if not is_admin(cb.from_user.id, app.settings) or app.ai is None:
        await cb.answer()
        return
    action = cb.data.split(":")
    if action[1] == "l" and len(action) == 3:   # 🌐 the test's language
        await bakeoff.set_test_lang(app.db, action[2])
    lang = await bakeoff.test_lang(app.db)
    models, h = await app.ai.ready_models(), await bakeoff.history(app.db, lang)
    if action[1] in ("t", "l") and len(action) == 3:
        pick = (await bakeoff.toggle(app.db, models, h, int(action[2])) if action[1] == "t" and action[2].isdigit()
                else await bakeoff.chosen(app.db, models, h))
        text, rows = bakeoff.picker(models, h, pick, lang)
        with contextlib.suppress(Exception):
            await cb.message.edit_text(text, reply_markup=keyboard(rows))
        await cb.answer()
    elif action[1] == "board":
        await cb.answer()
        await cb.message.answer(bakeoff.scoreboard(h, set(await app.ai.on_pi()) | set(models), app.ai.engine.model,
                                                   lang))
    elif action[1] == "go":
        pick = [m for m in models if m in await bakeoff.chosen(app.db, models, h)]
        if not pick:
            await cb.answer("Tick at least one model.", show_alert=True)
            return
        if app.ai.testing:
            await cb.answer("A test is already running.")
            return
        app.ai.testing = True
        await cb.answer()
        with contextlib.suppress(Exception):
            await cb.message.edit_reply_markup(reply_markup=None)
        name = bakeoff.LANG_NAMES.get(lang, lang)
        await cb.message.answer(f"🧪 Testing {len(pick)} model(s), {len(bakeoff.KEYS)} lines each, in {name}.\n"
                                "About a minute or two per model. Her daily AI lines wait meanwhile.")
        asyncio.create_task(_run_aitest(cb.message.chat.id, pick, app, lang), name="aitest")
    else:
        await cb.answer(M.OLD_BUTTON)


async def _run_aitest(chat_id: int, models: list[str], app: AppState, lang: str | None = None) -> None:
    from ..ai.ollama import Ollama
    engine = app.ai.engine
    app.ai.lines.hold(6 * 3600)
    try:
        with contextlib.suppress(Exception):
            await engine.unload()   # one model in RAM at a time
        status = await app.api.send_text(chat_id, bakeoff.progress_text("write", 0, 1, 0))
        started = time.monotonic()

        def show(phase):   # 📶 one message that keeps its time left up to date
            async def update(done, total):
                with contextlib.suppress(Exception):
                    await app.api.edit_text(chat_id, status,
                                            bakeoff.progress_text(phase, done, total, time.monotonic() - started))
            return update

        lang = lang or M.language
        results = await bakeoff.run(models, lambda name: Ollama(engine.url, name), langs=(lang,),
                                    on_progress=show("write"))
        judge_name = await app.ai.judge_model()   # ⚖️ the boss's pick (/aijudge), or the model in use
        judge = Ollama(engine.url, judge_name) if judge_name else None
        if judge is None:
            await app.api.send_text(chat_id, "⚖️ No judge (/aijudge): lines are kept on her checks alone.")
        elif await judge.has_model():
            await app.api.send_text(chat_id, f"⚖️ Now {short_model(judge_name)} reads every line to check it "
                                             "makes sense.")
            started = time.monotonic()
            await bakeoff.judge_all(results, judge, on_progress=show("judge"))
            with contextlib.suppress(Exception):
                await judge.unload()
        else:
            await app.api.send_text(chat_id, "⚖️ No judge this time: the judge isn't on the Pi "
                                             "(/aijudge to pick one).")
        await bakeoff.save_results(app.db, results)
        for i, result in enumerate(results):
            text, rows = bakeoff.report(result, i)
            await app.api.send_text(chat_id, text, buttons=rows or None)
        h = await bakeoff.record(app.db, results, day=time.strftime("%Y-%m-%d"), lang=lang)
        await app.api.send_text(chat_id, bakeoff.scoreboard(h, set(await app.ai.kept()), app.ai.engine.model, lang))
        await app.api.send_text(chat_id, "🧪 Done. ⭐ a line to keep it in her saved lines for good "
                                         "(tap again to take it back). /aimodel to switch models or 🗑 delete one: "
                                         "its score stays here.")
    except Exception:
        log.exception("AI test failed")
        with contextlib.suppress(Exception):
            await app.api.send_text(chat_id, "🧪 The test stopped halfway. Check pochi-logs.")
    finally:
        app.ai.testing = False
        app.ai.lines.release()


@router.callback_query(F.data.startswith("ait:"))
async def aitest_star(cb: CallbackQuery, app: AppState) -> None:
    """⭐ under a test result: keep that line in her saved lines (tap again: take it back out)."""
    if not is_admin(cb.from_user.id, app.settings):
        await cb.answer()
        return
    parts = cb.data.split(":")
    if len(parts) != 3 or not parts[1].isdigit() or not parts[2].isdigit():
        await cb.answer(M.OLD_BUTTON)
        return
    got = await bakeoff.star(app.db, int(parts[1]), int(parts[2]))
    await cb.answer({True: "⭐ Kept: she'll use it from now on", False: "Taken back out",
                     None: "That one can't be used (it would break the message)"}[got])


TABLE_STAYS_S = 10 * 60   # 🃏 the table's link stays this long, then vanishes


@router.message(Command("zafarrancho"))
async def zafarrancho_cmd(message: Message, command: CommandObject, app: AppState) -> None:
    """🃏 The boss: a new Zafarrancho table and its link. `/zafarrancho update` updates the game,
    `/zafarrancho partidas` sends the saved games as a file, `/zafarrancho https://…` saves its address."""
    if not is_admin(message.from_user.id, app.settings):
        await message.answer(M.NO_LINK)
        return
    from ..core import zafarrancho
    arg = (command.args or "").strip()
    if arg.lower() in ("update", "actualizar"):
        await message.answer(M.ZAF_UPDATING)
        await _update_game(message, app)
        return
    if arg.lower() in ("partidas", "games"):
        await _send_games(message)
        return
    if arg:
        if not re.fullmatch(r"https://[\w.-]+/?", arg):
            await message.answer(M.ZAF_BAD_ADDRESS)
            return
        await app.db.kv_set(zafarrancho.ADDRESS_KV, arg.rstrip("/"))
        await message.answer(M.ZAF_SAVED)
        return
    try:
        table = await zafarrancho.new_table(runner=app.runner,
                                            address=await app.db.kv_get(zafarrancho.ADDRESS_KV))
    except zafarrancho.GameTrouble as e:
        await message.answer(str(e))
        return
    log.info("zafarrancho: new table for the boss")
    from aiogram.types import LinkPreviewOptions
    tidy(after=TABLE_STAYS_S)   # 🧹 vanishes like her other replies, but gives the boss time to share the link
    await message.answer(M.ZAF_TABLE.format(code=table.code, link=table.link),
                         link_preview_options=LinkPreviewOptions(is_disabled=True))


async def _send_games(message: Message) -> None:
    from ..core import zafarrancho
    if message.chat.type != "private":
        await message.answer(M.ZAF_GAMES_PRIVATE)
        return
    try:
        games = await zafarrancho.saved_games()
    except zafarrancho.GameTrouble as e:
        await message.answer(str(e))
        return
    log.info("zafarrancho: sent the saved games to the boss (%d)", games.count)
    await message.answer_document(BufferedInputFile(games.data, zafarrancho.GAMES_FILE),
                                  caption=M.ZAF_GAMES.format(n=games.count))


async def _update_game(message: Message, app: AppState, confirmed: bool = False) -> None:
    from ..core import zafarrancho
    try:
        reply = await zafarrancho.update(app.runner, confirmed=confirmed)
    except zafarrancho.GameTrouble as e:
        reply = zafarrancho.Reply(str(e))
    rows = [[(M.ZAF_YES, "zaf:yes")], [(M.ZAF_NO, "zaf:no")]]
    await message.answer(reply.text, reply_markup=keyboard(rows) if reply.ask else None)


@router.callback_query(F.data.in_({"zaf:yes", "zaf:no"}))
async def zafarrancho_answer(cb: CallbackQuery, app: AppState) -> None:
    """The boss answers "a game would be lost, update anyway?"."""
    await cb.answer()
    if not is_admin(cb.from_user.id, app.settings):
        return
    if cb.data == "zaf:no":
        await cb.message.edit_text(M.ZAF_KEPT)
        return
    from ..core import zafarrancho
    await cb.message.edit_text(M.ZAF_UPDATING)
    await _update_game(cb.message, app, zafarrancho.still_valid(cb.message.date.timestamp(), time.time()))


@router.message(Command("phrases"))
async def phrases_cmd(message: Message, app: AppState) -> None:
    """💬 The boss: choose which of her lines Pochi uses, message by message (and 🧠 today's AI lines)."""
    if not is_admin(message.from_user.id, app.settings):
        await message.answer(M.NO_LINK)
        return
    text, rows = phrases.home_view("pochi", M.language, 0)
    await message.answer(text, reply_markup=keyboard(rows))


def _ai_lines_view(app: AppState) -> tuple[str, list]:
    text, rows = phrases_view(app.ai.lines)
    return text, rows + [[("‹ Back", "pz:h:pochi:0")]]


@router.callback_query(F.data.startswith("pz:"))
async def phrases_menu(cb: CallbackQuery, app: AppState) -> None:
    if not is_admin(cb.from_user.id, app.settings):
        await cb.answer()
        return
    p, lang = cb.data.split(":"), M.language
    try:
        if p[1] == "ai":
            if app.ai is None:
                await cb.answer("🧠 The AI isn't set up on this Pi.", show_alert=True)
                return
            text, rows = _ai_lines_view(app)
        elif p[2] not in phrases.NAMES:
            raise ValueError(p)
        elif p[1] == "h":
            text, rows = phrases.home_view(p[2], lang, int(p[3]))
        elif p[1] == "v":
            text, rows = phrases.home_view(p[2], lang, 0)
        elif p[1] == "k":
            text, rows = phrases.key_view(p[2], lang, int(p[3]))
        elif p[1] == "t":
            why = await phrases.toggle(app.db, p[2], lang, int(p[3]), int(p[4]))
            if why:
                await cb.answer(why, show_alert=True)
                return
            text, rows = phrases.key_view(p[2], lang, int(p[3]))
        else:
            raise ValueError(p)
    except (ValueError, IndexError):
        await cb.answer(M.OLD_BUTTON)
        return
    await cb.answer()
    with contextlib.suppress(Exception):
        await cb.message.edit_text(text, reply_markup=keyboard(rows))


@router.callback_query(F.data.startswith("ph:"))
async def phrases_tap(cb: CallbackQuery, app: AppState) -> None:
    """🧠 Today's AI lines (under 💬 /phrases): See all / New ones now / Remove today's."""
    if not is_admin(cb.from_user.id, app.settings) or app.ai is None:
        await cb.answer()
        return
    lines, what = app.ai.lines, cb.data.split(":", 1)[1]
    if what == "all":
        await cb.answer()
        await cb.message.answer_document(BufferedInputFile(phrases_text(lines).encode("utf-8"), "ai-phrases.txt"))
        return
    if what == "new":
        await lines.refresh()
        await cb.answer("🔄 Out with the old ones. New ones get written as soon as Pochi is free.",
                        show_alert=True)
    elif what == "del":
        await lines.remove_all()
        await cb.answer("🗑 Removed. Only her saved phrases until tomorrow.", show_alert=True)
    text, rows = _ai_lines_view(app)
    with contextlib.suppress(Exception):
        await cb.message.edit_text(text, reply_markup=keyboard(rows))


@router.message(Command("report"))
async def report_cmd(message: Message, app: AppState) -> None:
    """The boss: the weekly report right now (it also comes by itself on Sundays at 8 pm)."""
    if not is_admin(message.from_user.id, app.settings):
        await message.answer(M.NO_LINK)
        return
    await message.answer(await build_weekly(app.settings, app.db, time.time()))


@router.message(Command("wrapped"))
async def wrapped_cmd(message: Message, app: AppState) -> None:
    """👑 The boss: see your own Pochi Wrapped card now (everyone gets theirs on Dec 25 at 10 am)."""
    if not is_admin(message.from_user.id, app.settings):
        await message.answer(M.NO_LINK)
        return
    from ..core import wrapped
    card = await wrapped.preview(app.db, message.from_user.id, time.time(),
                                 await app.prefs.persona(message.from_user.id))
    if card is None:
        await message.answer("🎁 No downloads yet, so no card to show.")
        return
    png, caption = card
    await message.answer_photo(BufferedInputFile(png, "pochi-wrapped.png"),
                               caption=f"{caption}\n\n👀 Preview: everyone gets theirs on Dec 25 at 10 am.")


@router.callback_query(F.data == "wrapped:off")
async def wrapped_off(cb: CallbackQuery, app: AppState) -> None:
    """🙈 Under a Wrapped card: no card next year."""
    from ..core import wrapped
    await wrapped.opt_out(app.db, cb.from_user.id)
    with M.speaking(await app.prefs.persona(cb.from_user.id)):
        text = M.WRAPPED_OPTED_OUT
    await cb.answer(text, show_alert=True)
    with contextlib.suppress(Exception):
        await cb.message.edit_reply_markup(reply_markup=None)


@router.message(Command("label"))
async def label_cmd(message: Message, app: AppState, command: CommandObject) -> None:
    """The boss: give a site its own caption emoji and name (/label vimeo.com 🟦 Vimeo)."""
    if not is_admin(message.from_user.id, app.settings):
        await message.answer(M.NO_LINK)
        return
    try:
        domain, emoji, name = parse_label(command.args or "")
    except ValueError as e:
        await message.answer(str(e))
        return
    set_custom_label(domain, emoji, name)
    await app.db.kv_set(f"label:{domain}", f"{emoji}|{name}" if emoji else None)
    await message.answer(f"✅ {domain} captions now start with {emoji} {name}" if emoji
                         else f"✅ {domain} is back to the default 🛸 caption")


@router.message(Command("status"))
async def status_cmd(message: Message, app: AppState) -> None:
    queued, running = await app.queue.counts()
    own = [(j.id, j.status) for j in await app.queue.jobs_for_user(message.from_user.id)]
    snap = StatusSnapshot(queued=queued, running=running, own_jobs=own, ig=await app.ig_guard.status(),
                          uptime_s=time.time() - app.started_at, versions=app.versions,
                          ig_budget=await app.ig_guard.daily_budget(),
                          ig_paused=await app.ig_guard.paused(),
                          ig_stranger_until=await app.ig_guard.stranger_until())
    await message.answer(format_status(snap, is_admin(message.from_user.id, app.settings)))


async def _everyone(app: AppState) -> list[tuple[int, str]]:
    names = {}
    for uid in app.settings.allowed_user_ids:
        if (n := await app.db.user_name(uid)):
            names[uid] = n
    return people(app.settings.admin_id, set(app.settings.allowed_user_ids), app.access.added, names)


async def _card(message: Message, app: AppState, uid: int, who: str | None = None, rows=None) -> None:
    """Send a stats card (tidied away like every command reply)."""
    text = format_info(await app.db.user_profile(uid), await app.db.stats_for(uid), is_admin(uid, app.settings), who)
    await message.answer(text, parse_mode="HTML", reply_markup=keyboard(rows) if rows else None)


@router.message(Command("info", "stats"))   # /stats: the old v1 name
async def info_cmd(message: Message, app: AppState, command: CommandObject) -> None:
    uid = message.from_user.id
    if not is_admin(uid, app.settings):
        await _card(message, app, uid)
        return
    everyone = await _everyone(app)
    if command.args:   # /info Ana: the boss looks someone up
        found = find_people(everyone, command.args)
        if len(found) == 1:
            await _card(message, app, found[0][0], found[0][1])
        elif found:
            await message.answer("Who do you mean?", reply_markup=keyboard(people_buttons(found)))
        else:
            await message.answer(f"No one called \"{command.args.strip()}\" can use the bot. Send /info to see everyone.")
        return
    await _card(message, app, uid, rows=people_buttons(everyone))   # own card + a button per person


@router.callback_query(F.data.startswith("info:"))
async def info_button(cb: CallbackQuery, app: AppState) -> None:
    await cb.answer()
    if not is_admin(cb.from_user.id, app.settings):
        return
    target = int(cb.data.split(":", 1)[1])
    match = [p for p in await _everyone(app) if p[0] == target]
    if match:
        await _card(cb.message, app, target, match[0][1])


# ---- 🏴‍☠️ torrents through Seedr --------------------------------------------------------------------------

@router.message(Command("seedr"))
async def seedr_cmd(message: Message, app: AppState) -> None:
    """🏴‍☠️ Seedr: connect once with a personal token from Seedr's site (/seedr token ...), or see its space."""
    if not is_admin(message.from_user.id, app.settings) or app.seedr is None:
        await message.answer(M.NO_LINK)
        return
    text = message.text or ""
    if " token" in text.lower():
        with contextlib.suppress(Exception):   # the token leaves the chat first, whatever happens next
            await app.api.delete(message.chat.id, message.message_id)
        token = parse_token(text)
        if token is None:
            await message.answer("🏴‍☠️ Send it all in one message:\n/seedr token PASTE-YOUR-TOKEN")
            return
        if app.redactor is not None:
            app.redactor.add([token])
        try:
            await app.seedr.connect(token)
        except SeedrError as e:
            log.info("Seedr: the token was refused")
            await message.answer(f"🏴‍☠️ {e}")
            return
        except Exception:
            log.warning("Seedr: couldn't reach Seedr to check the token")
            await message.answer("🏴‍☠️ Couldn't reach Seedr right now, try again in a bit.")
            return
        log.info("Seedr: connected")
        await message.answer("✅ Seedr connected! I deleted your message. Send me a magnet link any time 🏴‍☠️")
        return
    if app.seedr.connected():
        try:
            used, most = await app.seedr.space()
            text = (f"🏴‍☠️ Seedr is connected.\nSpace: {human_size(used)} of {human_size(most)} used.\n\n"
                    "Send me a magnet link and I'll do the rest.")
        except NotConnected:
            text = "🏴‍☠️ Seedr no longer accepts the token. Disconnect, then send /seedr to connect a new one."
        except Exception:
            text = "🏴‍☠️ Seedr is connected, but didn't answer just now."
        await message.answer(text, reply_markup=keyboard([[("🔌 Disconnect", "seedr:off")]]))
        return
    await message.answer(f"🏴‍☠️ To connect Seedr (once):\n1. Open {TOKENS_PAGE} and log in\n"
                         "2. Make a new token and copy it\n3. Send me: /seedr token PASTE-IT-HERE\n\n"
                         "I delete that message right away. No password needed.")


@router.callback_query(F.data == "seedr:off")
async def seedr_off(cb: CallbackQuery, app: AppState) -> None:
    if not is_admin(cb.from_user.id, app.settings) or app.seedr is None:
        await cb.answer()
        return
    app.seedr.disconnect()
    log.info("Seedr: disconnected by the boss")
    await cb.message.edit_text("🔌 Seedr disconnected (its token is deleted). Send /seedr to connect it again.")
    await cb.answer()


@router.callback_query(F.data.startswith("tp:"))
async def torrent_pick(cb: CallbackQuery, app: AppState) -> None:
    """📋 What to send from a finished torrent: tick files, send, just the videos, or cancel."""
    if app.torrents is None:
        await cb.answer()
        return
    await cb.answer(await app.torrents.tap(cb.data, cb.from_user.id, is_admin(cb.from_user.id, app.settings)))


# ---- 💬 OpenSubtitles (for the Find subtitles button) -----------------------------------------------------

@router.message(Command("opensubs"))
async def opensubs_cmd(message: Message, app: AppState) -> None:
    """💬 /opensubs key KEY (5 a day), /opensubs login USER PASSWORD (20 a day), or see how it's set up."""
    if not is_admin(message.from_user.id, app.settings) or app.opensubs is None:
        await message.answer(M.NO_LINK)
        return
    words = (message.text or "").split(maxsplit=3)
    what = words[1].lower() if len(words) > 1 else ""
    if what in ("key", "login"):
        with contextlib.suppress(Exception):   # the key or password leaves the chat first
            await app.api.delete(message.chat.id, message.message_id)
        if app.redactor is not None:
            app.redactor.add(words[2:])
        try:
            if what == "key" and len(words) == 3:
                await app.opensubs.connect(words[2])
                log.info("OpenSubtitles: connected (5 downloads a day)")
                await message.answer("✅ OpenSubtitles connected: 5 subtitles a day. 💬 Find subtitles now shows "
                                     "under torrent movies and episodes.\nFor 20 a day, also send:\n"
                                     "/opensubs login USERNAME PASSWORD")
            elif what == "login" and len(words) == 4:
                allowed = await app.opensubs.login(words[2], words[3])
                log.info("OpenSubtitles: signed in (%d downloads a day)", allowed)
                await message.answer(f"✅ Signed in to OpenSubtitles: {allowed} subtitles a day. I deleted your "
                                     "message; the sign-in is kept privately on the Pi to renew it each day.")
            else:
                await message.answer("💬 Send it in one message: /opensubs key YOUR-KEY, or "
                                     "/opensubs login USERNAME PASSWORD")
        except OpenSubsError as e:
            log.info("OpenSubtitles: refused")
            await message.answer(f"💬 {e}")
        except Exception:
            log.warning("OpenSubtitles: couldn't reach it")
            await message.answer("💬 Couldn't reach OpenSubtitles right now, try again in a bit.")
        return
    if app.opensubs.connected():
        plan = "signed in (20 a day)" if app.opensubs.signed_in() else "API key only (5 a day)"
        await message.answer(f"💬 OpenSubtitles is connected: {plan}.\nEach person picks their language in "
                             "/settings → 💬 Subtitles.", reply_markup=keyboard([[("🔌 Disconnect", "os:off")]]))
        return
    await message.answer(f"💬 To connect OpenSubtitles (once):\n1. Make a free account and open {CONSUMERS_PAGE}\n"
                         "2. Create a consumer (type: personal use) and copy its API key\n"
                         "3. Send me: /opensubs key PASTE-IT-HERE\n\n"
                         "That gives 5 subtitles a day. For 20, also send /opensubs login USERNAME PASSWORD. "
                         "I delete those messages right away.")


@router.callback_query(F.data == "os:off")
async def opensubs_off(cb: CallbackQuery, app: AppState) -> None:
    if not is_admin(cb.from_user.id, app.settings) or app.opensubs is None:
        await cb.answer()
        return
    app.opensubs.disconnect()
    log.info("OpenSubtitles: disconnected by the boss")
    await cb.message.edit_text("🔌 OpenSubtitles disconnected (key and sign-in deleted).")
    await cb.answer()


@router.callback_query(F.data.startswith("fs:"))
async def find_subtitles(cb: CallbackQuery, app: AppState) -> None:
    """💬 Find subtitles under a torrent video: in the person's language, then burned in."""
    if app.findsubs is None:
        await cb.answer()
        return
    problem = await app.findsubs.check(cb.data, cb.from_user.id)
    if problem not in (None, M.NOT_YOURS, M.SUBS_NOT_CONNECTED) and app.buttons is not None:
        await app.buttons.tapped(cb.message, cb.data)   # too old: a dead button goes
    if problem:
        await cb.answer(problem, show_alert=True)
        return
    lang = await app.prefs.sub_lang(cb.from_user.id) if app.prefs is not None else "es"
    await cb.answer(M.LOOKING)   # right away: Telegram gives up on slow answers to a tap
    if app.buttons is not None:      # used once: the button goes
        await app.buttons.tapped(cb.message, cb.data)
    await app.findsubs.tap(cb.data, cb.from_user.id, lang)
