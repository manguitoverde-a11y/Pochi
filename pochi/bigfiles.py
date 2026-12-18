"""🚀 Big files: Pochi runs her own Telegram server on the Pi, so she can send (and receive) up to 1.8 GB.

Off by default. The boss turns it on from 👑 Boss settings:
  1. Telegram needs two numbers (api_id, api_hash) from my.telegram.org. The installer asks for them,
     or the boss pastes them in the chat (Pochi deletes that message right away). They live in the
     private config file, next to the bot token.
  2. The first time, Pochi builds the server (telegram-bot-api, by Telegram) into ~/.local/bin.
  3. She starts it as its own service (pochi-bigfiles), logs out of Telegram's cloud server and restarts
     herself talking to the local one.
Turning it off stops the server and goes back to the cloud. Telegram makes a bot wait 10 minutes after
leaving the cloud before it can come back, so a quick off after an on means a short pause."""
from __future__ import annotations

import asyncio
import contextlib
import logging
import math
import os
import re
import shutil
import time
from dataclasses import dataclass
from pathlib import Path

from .config import read_env_file
from .core.errors import ToolFailed

log = logging.getLogger(__name__)

LOCAL_URL = "http://127.0.0.1:8081"
UNIT_NAME = "pochi-bigfiles.service"
REPO = "https://github.com/tdlib/telegram-bot-api.git"
TOOLS = ("git", "cmake", "g++", "gperf", "make")
HEADERS = {"zlib1g-dev": "/usr/include/zlib.h", "libssl-dev": "/usr/include/openssl/ssl.h"}
APT_LINE = "sudo apt install -y git cmake g++ gperf make zlib1g-dev libssl-dev"
COOL_S = 600          # Telegram: after leaving the cloud server, 10 minutes before coming back
BUILD_TIMEOUT_S = 3 * 3600
MEDIA_DIRS = {"videos", "documents", "photos", "animations", "music", "voice", "video_notes", "stickers",
              "thumbnails", "temp"}
KEEP_DAYS = 1

# What Pochi tells the boss (the Boss page confirmations are in bot/prefs.py). Phone width: 34 characters.
ASK_KEYS = ("i need 2 numbers from Telegram\n"
            "first uwu\n\n"
            "1. open my.telegram.org and\n"
            "   log in with ur phone\n"
            "2. tap API development tools\n"
            "   (any app name works)\n"
            "3. paste both here, like:\n"
            "1234567 a1b2c3d4e5f6…\n\n"
            "i'll delete ur message right\n"
            "away 🔒")
KEYS_SAVED = "✓ got them, ur message is gone 🔒"
NEEDS_TOOLS = ("i need a few build tools first\n"
               "🛠️ on the Pi, run:\n\n{apt}\n\n"
               "(or run the installer again),\n"
               "then tap 🚀 Big files again")
BUILDING = ("🚀 setting up big files… {pct}%\n"
            "{bar}\n"
            "building the server\n"
            "(first time only, ~30–60 min)")
SWITCHING_ON = "🚀 switching to big files…\nback in a sec uwu"
SWITCHING_OFF = ("switching back to normal…\n"
                 "give me {mins} min uwu\n"
                 "links sent now wait in line,\n"
                 "nothing gets lost")
SWITCHING_OFF_NOW = "switching back to normal…\nback in a sec uwu"
NEWS = {"on": "✓ big files are on!!\nvideos up to 1.8 GB now owo",
        "off": "✓ back to normal!\n50 MB limit again",
        "failed": ("⚠️ big files couldn't start,\n"
                   "so i'm back to normal.\n"
                   "if it keeps happening, paste\n"
                   "the api_id and api_hash again"),
        "missing": ("🚀 big files was on in ur backup,\n"
                    "but this Pi doesn't have\n"
                    "its server yet, so i'm on\n"
                    "normal for now 💕\n"
                    "to turn it back on:\n"
                    "/settings → 👑 Boss → 🚀")}
BUILD_FAILED = ("⚠️ couldn't build the big files\n"
                "server 😭 still on normal,\n"
                "try again later\n({why})")
NOT_READY = ("⚠️ the big files server didn't\n"
             "answer, so i stayed on normal.\n"
             "usually it's a wrong api_id\n"
             "or api_hash: paste them again")


# ---- the two numbers -------------------------------------------------------------------------------------
_KEYS = re.compile(r"^\s*(\d{5,12})\s+([0-9a-fA-F]{32})\s*$")


def parse_keys(text: str) -> tuple[str, str] | None:
    """'1234567 a1b2…' (api_id then api_hash) from the boss's message."""
    m = _KEYS.match(text or "")
    return (m.group(1), m.group(2).lower()) if m else None


def keys_from(config_path: Path) -> tuple[str, str] | None:
    try:
        env = read_env_file(config_path)
    except OSError:
        return None
    return parse_keys(f"{env.get('TELEGRAM_API_ID', '')} {env.get('TELEGRAM_API_HASH', '')}")


def save_keys(config_path: Path, api_id: str, api_hash: str) -> None:
    """Into the private config (chmod 600), replacing old ones. The server reads them from there too."""
    path = Path(config_path)
    lines = path.read_text(encoding="utf-8").splitlines() if path.exists() else []
    lines = [ln for ln in lines if ln.split("=", 1)[0].strip() not in ("TELEGRAM_API_ID", "TELEGRAM_API_HASH")]
    lines += [f"TELEGRAM_API_ID={api_id}", f"TELEGRAM_API_HASH={api_hash}"]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    path.chmod(0o600)


# ---- the server ------------------------------------------------------------------------------------------
_PCT = re.compile(r"^\[\s*(\d{1,3})%\]")


def build_percent(line: str) -> int | None:
    m = _PCT.match(line.strip())
    return int(m.group(1)) if m else None


def bar(pct: int, width: int = 10) -> str:
    done = max(0, min(width, round(pct * width / 100)))
    return "▓" * done + "░" * (width - done)


def unit_text(binary: Path, config_path: Path, workdir: Path) -> str:
    return (f"[Unit]\nDescription=Pochi big files (her own Telegram Bot API server)\n"
            f"After=network-online.target\n\n"
            f"[Service]\nEnvironmentFile={config_path}\n"
            f"ExecStart={binary} --local --http-ip-address=127.0.0.1 --http-port=8081 "
            f"--dir={workdir} --temp-dir={workdir / 'tmp'}\n"
            f"Restart=on-failure\nRestartSec=10\n\n"
            f"[Install]\nWantedBy=default.target\n")


class LocalServer:
    def __init__(self, runner, home: Path, data_dir: Path, config_path: Path, which=shutil.which,
                 headers: dict | tuple = HEADERS):
        self.runner, self.config_path = runner, Path(config_path)
        self.binary = Path(home) / ".local/bin/telegram-bot-api"
        self.prefix = Path(home) / ".local"
        self.src = Path(home) / ".local/src/telegram-bot-api"
        self.workdir = Path(data_dir) / "bot-api"
        self.unit_path = Path(home) / ".config/systemd/user" / UNIT_NAME
        self.which, self.headers = which, dict(headers or {})
        self.ping = None    # async () -> bool, set by the app (asks the server who it is)

    def installed(self) -> bool:
        return self.binary.exists()

    def missing(self) -> list[str]:
        return ([t for t in TOOLS if not self.which(t)]
                + [pkg for pkg, header in self.headers.items() if not Path(header).exists()])

    async def _run(self, argv: list[str], stage: str, timeout: float = 120, on_output=None) -> None:
        res = await self.runner.run(argv, timeout=timeout, stage=stage, on_output=on_output)
        if res.returncode != 0:
            raise ToolFailed(stage, res.tail())

    async def build(self, progress) -> None:
        """git clone + cmake (about 30–60 minutes on a Pi 5). Leaves only the program behind."""
        shutil.rmtree(self.src, ignore_errors=True)
        self.src.parent.mkdir(parents=True, exist_ok=True)
        log.info("Big files: setting up the local server (first time only)")
        try:
            log.info("Big files: step 1 of 3, downloading the server's source code")
            await self._run(["git", "clone", "--recursive", "--depth", "1", "--shallow-submodules", REPO,
                             str(self.src)], "build", timeout=1800)
            log.info("Big files: step 2 of 3, preparing the build")
            await self._run(["cmake", "-S", str(self.src), "-B", str(self.src / "build"),
                             "-DCMAKE_BUILD_TYPE=Release", f"-DCMAKE_INSTALL_PREFIX={self.prefix}"],
                            "build", timeout=600)
            last = {"pct": -1, "logged": 0}
            log.info("Big files: step 3 of 3, building (30-60 min on a Pi 5)")

            async def on_line(line: str) -> None:
                pct = build_percent(line)
                if pct is not None and pct != last["pct"]:
                    last["pct"] = pct
                    if pct // 10 * 10 > last["logged"]:   # pochi-logs: every 10%
                        last["logged"] = pct // 10 * 10
                        log.info("Big files: building %d%%", last["logged"])
                    await progress(pct)
            await self._run(["cmake", "--build", str(self.src / "build"), "--target", "install", "-j", "2"],
                            "build", timeout=BUILD_TIMEOUT_S, on_output=on_line)
        finally:
            shutil.rmtree(self.src, ignore_errors=True)   # ~1 GB of build files: the SD card wants it back
        if not self.installed():
            raise ToolFailed("build", "the server program wasn't made")
        log.info("Big files: server built")

    async def start(self) -> None:
        (self.workdir / "tmp").mkdir(parents=True, exist_ok=True)
        self.unit_path.parent.mkdir(parents=True, exist_ok=True)
        text = unit_text(self.binary, self.config_path, self.workdir)
        moved = self.unit_path.exists() and self.unit_path.read_text(encoding="utf-8") != text
        self.unit_path.write_text(text, encoding="utf-8")
        await self._run(["systemctl", "--user", "daemon-reload"], "server")
        await self._run(["systemctl", "--user", "enable", "--now", UNIT_NAME], "server")
        if moved:   # its folders changed (the rename): start it again with the new ones
            await self._run(["systemctl", "--user", "restart", UNIT_NAME], "server")

    async def stop(self) -> None:
        with contextlib.suppress(Exception):
            await self._run(["systemctl", "--user", "disable", "--now", UNIT_NAME], "server")

    async def ready(self, tries: int = 30, delay: float = 2.0) -> bool:
        """Up and logged in (it answers 'who am I'), within about a minute."""
        for _ in range(tries):
            with contextlib.suppress(Exception):
                if self.ping is not None and await self.ping():
                    return True
            await asyncio.sleep(delay)
        return False

    def tidy(self, now: float | None = None) -> int:
        """Files the server kept (downloads from Telegram, half-done uploads) older than a day.
        Its own login files are never touched."""
        now = time.time() if now is None else now
        if not self.workdir.is_dir():
            return 0
        gone = 0
        for path in self.workdir.rglob("*"):
            rel = path.relative_to(self.workdir).parts
            media = rel[0] == "tmp" or (len(rel) > 2 and rel[1] in MEDIA_DIRS)
            if media and path.is_file() and now - path.stat().st_mtime > KEEP_DAYS * 86400:
                with contextlib.suppress(OSError):
                    path.unlink()
                    gone += 1
        return gone


# ---- the switch ------------------------------------------------------------------------------------------
@dataclass
class Startup:
    local: bool              # talk to Pochi's own server
    wait_s: float = 0.0      # Telegram's 10 minutes before the cloud takes her back
    news: str | None = None  # "on" | "off" | "failed" | "missing": what to tell the boss once she's up


def _wait(out_at: str | None, now: float) -> float:
    return max(0.0, float(out_at or 0) + COOL_S - now)


async def big_startup(db, server, clock=time.time) -> Startup:
    """Before Pochi connects: which server to use, and whether to wait first."""
    news = await db.kv_get("big_news")
    if news:
        await db.kv_set("big_news", None)
    if await db.kv_get("big") == "1" and not server.installed():
        log.warning("Big files: on in the data, but this Pi has no local server yet (fresh install?); using normal")
        await db.kv_set("big", "0")
        return Startup(False, 0.0, "missing")
    if await db.kv_get("big") == "1":
        ok = False
        with contextlib.suppress(Exception):
            await server.start()
            ok = await server.ready()
        if ok:
            return Startup(True, 0.0, news)
        log.warning("Big files: the local server didn't answer; going back to the cloud")
        await server.stop()
        await db.kv_set("big", "0")
        return Startup(False, _wait(await db.kv_get("big_out_at"), clock()), "failed")
    return Startup(False, _wait(await db.kv_get("big_out_at"), clock()), news)


class BigFiles:
    def __init__(self, db, server, config_path: Path, log_out, restart, notify, clock=time.time,
                 local: bool = False):
        self.db, self.server, self.config_path = db, server, Path(config_path)
        self.log_out, self.restart, self.notify, self.clock = log_out, restart, notify, clock
        self.state = "on" if local else "off"     # "off" | "building" | "starting" | "on"
        self._task: asyncio.Task | None = None

    def has_keys(self) -> bool:
        return keys_from(self.config_path) is not None

    def save_keys(self, api_id: str, api_hash: str) -> None:
        save_keys(self.config_path, api_id, api_hash)

    def wait_minutes(self, out_at: str | None) -> int:
        return math.ceil(_wait(out_at, self.clock()) / 60)

    async def minutes_if_off(self) -> int:
        return self.wait_minutes(await self.db.kv_get("big_out_at"))

    async def turn_on(self, progress=None, done=None) -> str:
        """'keys' (ask for them) | 'tools' (missing on the Pi) | 'building' | 'switching' | 'busy'."""
        if self.state in ("building", "starting"):
            return "busy"
        if not self.has_keys():
            return "keys"
        if not self.server.installed():
            if self.server.missing():
                return "tools"
            self.state = "building"
            self._task = asyncio.create_task(self._then(self._build_then_go(progress), done), name="big-build")
            return "building"
        self.state = "starting"
        self._task = asyncio.create_task(self._then(self._go(), done), name="big-start")
        return "switching"

    @staticmethod
    async def _then(work, done) -> None:
        """Run the switch, then let the caller tidy its messages (whatever happened)."""
        try:
            await work
        except Exception:
            log.exception("Big files: switching failed")
        finally:
            if done is not None:
                with contextlib.suppress(Exception):
                    await done()

    async def wait(self) -> None:
        if self._task is not None:
            await self._task

    async def _build_then_go(self, progress) -> None:
        async def quiet(pct: int) -> None:
            if progress is not None:
                with contextlib.suppress(Exception):
                    await progress(pct)
        try:
            await self.server.build(quiet)
        except Exception as e:
            log.warning("Big files: build failed: %s", e)
            self.state = "off"
            await self.notify(BUILD_FAILED.format(why=str(e)[:120]))
            return
        await self._go()

    async def _go(self) -> None:
        self.state = "starting"
        ok = False
        try:
            await self.server.start()
            ok = await self.server.ready()
        except Exception as e:
            log.warning("Big files: couldn't start the server: %s", e)
        if not ok:
            await self.server.stop()
            self.state = "off"
            await self.notify(NOT_READY)
            return
        try:
            await self.log_out()            # leave Telegram's cloud server: updates come to ours now
        except Exception as e:
            log.warning("Big files: logging out of the cloud server failed (%s); switching anyway", e)
        await self.db.kv_set("big", "1")
        await self.db.kv_set("big_out_at", str(self.clock()))
        await self.db.kv_set("big_news", "on")
        log.info("Big files: on, restarting on the local server")
        self.restart()

    async def turn_off(self) -> int:
        """Back to the cloud. Returns the minutes Pochi will pause (Telegram's rule)."""
        mins = await self.minutes_if_off()
        await self.db.kv_set("big", "0")
        await self.db.kv_set("big_news", "off")
        with contextlib.suppress(Exception):
            await self.log_out()            # leave our server cleanly
        await self.server.stop()
        self.state = "off"
        log.info("Big files: off, restarting on the cloud server (pause %d min)", mins)
        self.restart()
        return mins


def server_for(runner, data_dir: Path, config_path: Path) -> LocalServer:
    return LocalServer(runner, home=Path(os.path.expanduser("~")), data_dir=data_dir, config_path=config_path)
