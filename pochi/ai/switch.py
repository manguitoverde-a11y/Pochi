"""The 🧠 Boss switch for the experimental AI. Remembered across restarts. Off frees the model's RAM at once.

States: off · missing (the AI engine, Ollama, isn't installed) · downloading (first time: the model) · on."""
from __future__ import annotations

import asyncio
import re
import contextlib
import logging
import time
from pathlib import Path

from ..text import messages as M
from .perf import AiPerf, cpu_percent

log = logging.getLogger(__name__)

# One model: Fiendish LLAMA 3B, a roleplay tune of Meta's Llama 3.2 3B (English-first, stays in character).
# /aimodel <name> tries any other Ollama or Hugging Face model; /aimodel alone comes back to this one.
DEFAULT_MODEL = "hf.co/SicariusSicariiStuff/Fiendish_LLAMA_3B_GGUF:Q4_K_M"
OLD_BUILT_INS = {"qwen2.5:1.5b", "qwen3:1.7b", "qwen3.5:2b", "gemma3:1b", "llama3.2:3b"}   # the old 🔄 list
_MODEL_NAME = re.compile(r"[\w.\-/:]{2,120}")


def valid_model(name: str) -> bool:
    """A model name like 'llama3.2:3b' or 'hf.co/user/Model-GGUF:Q4_K_M' (nothing else gets near the Pi)."""
    return bool(_MODEL_NAME.fullmatch(name or ""))


def short_model(name: str) -> str:
    """'hf.co/SicariusSicariiStuff/Fiendish_LLAMA_3B_GGUF:Q4_K_M' -> 'Fiendish_LLAMA_3B' (fits a phone)."""
    base = name.split("/")[-1]
    if name.startswith("hf.co/"):
        base = base.split(":")[0]
    return re.sub(r"[_-]GGUF$", "", base, flags=re.I)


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


MISSING = ("🧠 The AI engine (Ollama) isn't installed on the Pi yet. Run the installer again and answer "
           "yes to the AI step, then turn this on.")


class AiSwitch:
    def __init__(self, db, engine, lines, notify=None, clock=time.monotonic, free_ram=free_ram):
        self.db, self.engine, self.lines, self.notify = db, engine, lines, notify
        self.clock, self.free_ram = clock, free_ram
        self.since: float | None = None
        self.state = "off"
        self._pull: asyncio.Task | None = None

    @property
    def on(self) -> bool:
        return self.state == "on"

    async def wanted(self) -> bool:
        return await self.db.kv_get("ai") == "1"

    async def restore(self) -> None:
        """At startup: the model the boss picked, and back on if they left it on."""
        model = await self.db.kv_get("ai_model")
        if model in OLD_BUILT_INS and await self.db.kv_get("ai_model_by") != "aimodel":
            # picked from the old 🔄 list (not with /aimodel): move to the new default
            log.info("AI model: moving from %s to %s", model, short_model(DEFAULT_MODEL))
            with contextlib.suppress(Exception):
                await self.engine.delete(model)
            await self.db.kv_set("ai_model", DEFAULT_MODEL)
            model = DEFAULT_MODEL
        if model and valid_model(model):
            self.engine.model = model
        await self.lines.load()   # today's lines from before a restart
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
        M.ai = None
        if self._pull is not None:
            self._pull.cancel()
        with contextlib.suppress(Exception):
            await self.engine.unload()   # its RAM comes back right away
        log.info("AI off")

    async def set_model(self, name: str | None) -> str:
        """/aimodel: switch to another model (None = back to the default). The old one is deleted (SD space)
        and the numbers start fresh, for a fair comparison."""
        old, new = self.engine.model, name or DEFAULT_MODEL
        if new == old:
            return new
        was_on = self.state in ("on", "downloading")
        if was_on:
            await self.turn_off()
        log.info("AI model: switching from %s to %s (the old one is deleted)", short_model(old), short_model(new))
        with contextlib.suppress(Exception):
            await self.engine.delete(old)
        self.engine.model = new
        await self.db.kv_set("ai_model", new)
        await self.db.kv_set("ai_model_by", "aimodel")   # the boss's own pick: kept as it is
        self.lines.stats = type(self.lines.stats)()
        self.lines.perf = AiPerf()
        if was_on:
            await self.turn_on()
        return new

    async def dashboard(self) -> str:
        """The Boss page's AI section: what's running, its RAM, uptime and speed. Short lines for phones."""
        if self.state != "on":
            return self.summary()
        try:
            ram = await self.engine.ram()
        except Exception:
            ram = 0
        mins = int((self.clock() - (self.since or self.clock())) // 60)
        lines = [f"🧠 AI: on · {short_model(self.engine.model)}",
                 f"  RAM: {_gb(ram)} in use" if ram else "  RAM: model asleep (wakes when needed)",
                 f"  Pi has {_gb(self.free_ram())} free",
                 f"  On for {mins // 60}h {mins % 60:02d}m"]
        _, cpu, n = self.lines.perf.avg("lines")
        if n:
            lines.append(f"  CPU while thinking: {cpu}%")
        ls = self.lines.stats
        tries = ls.written + ls.rejected
        if tries:
            lines += [f"  Lines: {ls.written} written · {round(100 * ls.rejected / tries)}% rejected",
                      f"    {ls.seconds / tries:.1f} s each"]
        else:
            lines.append("  Lines: none yet")
        lines.append("  Today's lines: " + ("ready ✅" if not self.lines.due() else "next quiet moment"))
        lines.append("  Writes once a day, while I'm idle")
        return "\n".join(lines)

    def summary(self) -> str:
        if self.state == "missing":
            return MISSING
        if self.state == "downloading":
            return "🧠 AI: downloading the model (a few minutes, first time only)"
        if self.state == "on":
            return f"🧠 AI: on · {self.engine.model}"
        return (f"🧠 AI (experimental): off · {getattr(self.engine, 'model', '')}\n"
                "Writes fresh lines for her messages once a day, while she's idle.")
