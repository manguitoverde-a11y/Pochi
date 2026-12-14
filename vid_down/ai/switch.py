"""The 🧠 Boss switch for the experimental AI. Remembered across restarts. Off frees the model's RAM at once.

States: off · missing (the AI engine, Ollama, isn't installed) · downloading (first time: the model) · on."""
from __future__ import annotations

import asyncio
import contextlib
import logging
import time
from dataclasses import dataclass
from pathlib import Path

from ..text import messages as M
from .perf import AiPerf, cpu_percent
from .writer import CHAT_OOPS, ChatMemory, chat_reply, language

log = logging.getLogger(__name__)

MODELS = ("qwen2.5:1.5b", "qwen3:1.7b", "qwen3.5:2b", "gemma3:1b")   # the 🔄 Model button cycles these


def free_ram(meminfo: Path = Path("/proc/meminfo")) -> int:
    """Bytes of RAM the Pi still has available."""
    try:
        for line in meminfo.read_text().splitlines():
            if line.startswith("MemAvailable:"):
                return int(line.split()[1]) * 1024
    except (OSError, ValueError, IndexError):
        pass
    return 0


def _gb(n: float) -> str:
    return f"{n / 1e9:.1f} GB"


@dataclass
class ChatStats:
    replies: int = 0
    fallbacks: int = 0
    seconds: float = 0.0

    def record(self, seconds: float, ok: bool) -> None:
        self.seconds += seconds
        if ok:
            self.replies += 1
        else:
            self.fallbacks += 1


MISSING = ("🧠 The AI engine (Ollama) isn't installed on the Pi yet. Run the installer again and answer "
           "yes to the AI step, then turn this on.")


class AiSwitch:
    def __init__(self, db, engine, lines, notify=None, clock=time.monotonic, free_ram=free_ram):
        self.db, self.engine, self.lines, self.notify = db, engine, lines, notify
        self.clock, self.free_ram = clock, free_ram
        self.chat_stats = ChatStats()
        self.since: float | None = None
        self.state = "off"
        self.memory = ChatMemory()   # the last few messages per chat, for chatting back
        self._pull: asyncio.Task | None = None

    @property
    def on(self) -> bool:
        return self.state == "on"

    async def wanted(self) -> bool:
        return await self.db.kv_get("ai") == "1"

    async def restore(self) -> None:
        """At startup: the model the boss picked, and back on if they left it on."""
        model = await self.db.kv_get("ai_model")
        if model in MODELS:
            self.engine.model = model
        if await self.wanted():
            await self.turn_on(announce=False)

    async def turn_on(self, announce: bool = True) -> str:
        if not await self.engine.available():
            self.state = "missing"
            await self.db.kv_set("ai", "0")
            return self.state
        await self.db.kv_set("ai", "1")
        if await self.engine.has_model():
            self._go()
        else:
            self.state = "downloading"
            self._pull = asyncio.create_task(self._download(announce), name="ai-pull")
        return self.state

    async def _download(self, announce: bool) -> None:
        log.info("Downloading the AI model (%s), first time only", getattr(self.engine, "model", "?"))
        try:
            await self.engine.pull()
        except Exception as e:
            log.warning("Couldn't download the AI model: %s", e)
            self.state = "off"
            await self.db.kv_set("ai", "0")
            if self.notify:
                await self.notify(f"🧠 Couldn't download the AI model ({e}). Try turning it on again later.")
            return
        if self.state == "downloading":
            self._go()
            if self.notify and announce:
                await self.notify("🧠 The AI is ready and on! Turn it off any time in 👑 Boss settings.")

    def _go(self) -> None:
        self.state = "on"
        self.since = self.clock()
        self.lines.enabled = True
        M.ai = self.lines
        log.info("AI on")

    async def turn_off(self) -> None:
        await self.db.kv_set("ai", "0")
        self.state = "off"
        self.since = None
        self.lines.enabled = False
        self.lines.clear()
        self.memory = ChatMemory()
        M.ai = None
        if self._pull is not None:
            self._pull.cancel()
        with contextlib.suppress(Exception):
            await self.engine.unload()   # its RAM comes back right away
        log.info("AI off")

    async def next_model(self) -> str:
        """🔄 Model: the next one in MODELS. The old one is deleted (SD space) and the numbers start fresh."""
        old = self.engine.model
        new = MODELS[(MODELS.index(old) + 1) % len(MODELS)] if old in MODELS else MODELS[0]
        was_on = self.state in ("on", "downloading")
        if was_on:
            await self.turn_off()
        with contextlib.suppress(Exception):
            await self.engine.delete(old)
        self.engine.model = new
        await self.db.kv_set("ai_model", new)
        self.lines.stats = type(self.lines.stats)()
        self.lines.perf = AiPerf()
        self.chat_stats = ChatStats()
        if was_on:
            await self.turn_on()
        return new

    async def chat(self, persona: str, text: str, chat_id: int) -> str | None:
        """Chat back (timed for the dashboard). None = use the usual nudge."""
        self.lines.hold(90)   # the chat gets the model first: no fresh lines while they talk
        t0, c0 = self.clock(), self.lines.cpu()
        reply = await chat_reply(self.engine, persona, text, memory=self.memory, chat_id=chat_id)
        took, cpu = self.clock() - t0, cpu_percent(c0, self.lines.cpu())
        self.chat_stats.record(took, ok=reply is not None)
        self.lines.perf.record("chat", took, cpu)
        secs, avg_cpu, n = self.lines.perf.avg("chat")
        log.info("AI: Chat reply in %.1f s, CPU %d%% | avg %.1f s, %d%% (%d chat%s)%s", took, cpu, secs, avg_cpu, n,
                 "" if n == 1 else "s", "" if reply is not None else " - fell back")
        if reply is None:   # mid-chat: a chat line in the chat's language, not the link nudge
            lang = language(text, self.memory.get(chat_id)[1])
            return CHAT_OOPS[lang].get(persona, CHAT_OOPS[lang]["normal"])
        return reply

    async def dashboard(self) -> str:
        """The Boss page's AI section: what's running, its RAM, uptime and speed. Short lines for phones."""
        if self.state != "on":
            return self.summary()
        try:
            ram = await self.engine.ram()
        except Exception:
            ram = 0
        mins = int((self.clock() - (self.since or self.clock())) // 60)
        lines = [f"🧠 AI: on · {self.engine.model}",
                 f"  RAM: {_gb(ram)} in use" if ram else "  RAM: model asleep (wakes when needed)",
                 f"  Pi has {_gb(self.free_ram())} free",
                 f"  On for {mins // 60}h {mins % 60:02d}m"]
        cpu_n = [self.lines.perf.avg(k) for k in ("chat", "lines")]
        if any(n for _, _, n in cpu_n):
            total = sum(n for _, _, n in cpu_n)
            lines.append(f"  CPU while thinking: {round(sum(c * n for _, c, n in cpu_n) / total)}%")
        ls, cs = self.lines.stats, self.chat_stats
        tries, chats = ls.written + ls.rejected, cs.replies + cs.fallbacks
        if tries:
            lines += [f"  Lines: {ls.written} written · {round(100 * ls.rejected / tries)}% rejected",
                      f"    {ls.seconds / tries:.1f} s each"]
        else:
            lines.append("  Lines: none yet")
        if chats:
            lines += [f"  Chat: {cs.replies} repl{'y' if cs.replies == 1 else 'ies'} · {cs.seconds / chats:.1f} s each",
                      f"    {cs.fallbacks} fell back to the usual nudge"]
        else:
            lines.append("  Chat: none yet")
        return "\n".join(lines)

    def summary(self) -> str:
        if self.state == "missing":
            return MISSING
        if self.state == "downloading":
            return "🧠 AI: downloading the model (a few minutes, first time only)"
        if self.state == "on":
            return f"🧠 AI: on · {self.engine.model}"
        return (f"🧠 AI (experimental): off · {getattr(self.engine, 'model', '')}\n"
                "Writes her lines fresh and chats back. Uses RAM only while on.")
