"""The 🧠 Boss switch for the experimental AI. Remembered across restarts. Off frees the model's RAM at once.

States: off · missing (the AI engine, Ollama, isn't installed) · downloading (first time: the model) · on."""
from __future__ import annotations

import asyncio
import contextlib
import json
import logging
import re
import shutil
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


MIN_FREE = 4_000_000_000   # a new model needs this much room on the SD card (a 3B model is about 2 GB)
MODELS_KV = "ai_models"
DOWNLOADS_KV = "ai_downloading"
JUDGE_KV = "ai_judge_v2"   # (old "ai_judge" picks are ignored: the judge went off by default)
# ⚖️ who judges: a model's name, "use" (the model in use), or nothing/"off" = no judge


class NotEnoughSpace(Exception):
    def __init__(self, free: int):
        super().__init__(f"only {_gb(free)} free")
        self.free = free


def free_disk(path: str = "/") -> int:
    try:
        return shutil.disk_usage(path).free
    except OSError:
        return 0


def _gb(n: float) -> str:
    return f"{n / 1e9:.1f} GB"


MISSING = ("🧠 The AI engine (Ollama) isn't installed on the Pi yet. Run the installer again and answer "
           "yes to the AI step, then turn this on.")


class AiSwitch:
    def __init__(self, db, engine, lines, notify=None, clock=time.monotonic, free_ram=free_ram,
                 free_disk=free_disk, total_ram=None, make_engine=None):
        from . import ram
        self.db, self.engine, self.lines, self.notify = db, engine, lines, notify
        self.clock, self.free_ram, self.free_disk = clock, free_ram, free_disk
        self.total_ram = total_ram or ram.total_ram
        self.why_off = ""    # 💾 why the AI couldn't turn on (a model too big for this Pi)
        self.make_engine = make_engine or (lambda name: type(engine)(engine.url, name))
        self._downloads = None   # ⬇️ the task downloading /aimodel models, one at a time
        self.progress: dict[str, tuple[int, int]] = {}   # 📶 model -> (bytes done, bytes total) while downloading
        lines.room = self._room
        lines.judging = False  # ⚖️ off unless the boss picks the model in use as the judge (/aijudge)
        self.testing = False   # 🧪 /aitest is running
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
            too_big = await self._too_big()
            if too_big:   # 💾 it would never fit: don't even try
                self.state, self.why_off = "too_big", f"🧠 {short_model(self.engine.model)} is {too_big}. Pick a smaller one in /aimodel."
                await self.db.kv_set("ai", "0")
                log.warning("AI: %s is too big for this Pi's memory", short_model(self.engine.model))
                if self.notify:
                    await self.notify(self.why_off)
                return self.state
            await self._sync_judging()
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

    async def _size(self) -> int:
        there, model = await self.on_pi(), getattr(self.engine, "model", "")
        return there.get(model) or there.get(f"{model}:latest") or 0

    async def _too_big(self) -> str | None:
        """Too big for this Pi however much is free (more than the AI's share of its RAM)."""
        from .ram import why_not
        why = why_not(await self._size(), free=10 ** 15, total=self.total_ram())
        return why if why and why.startswith("too big") else None

    async def _room(self) -> str | None:
        """💾 Before writing: None if the model is loaded already or fits in the RAM free now."""
        from .ram import why_not
        ram_used = getattr(self.engine, "ram", None)
        try:
            if ram_used is not None and await ram_used() > 0:
                return None
        except Exception:
            return None
        return why_not(await self._size(), free=self.free_ram(), total=self.total_ram())

    async def kept(self) -> list[str]:
        """🧪 The models kept on the Pi for comparing (the one in use included)."""
        try:
            names = json.loads(await self.db.kv_get(MODELS_KV) or "[]")
        except ValueError:
            names = []
        return names or [self.engine.model]

    async def judge_model(self) -> str | None:
        """⚖️ The model that judges lines; None = no judge (the default: small models made harsh, unreliable
        judges). A picked judge that's gone from the Pi means no judge."""
        picked = await self.db.kv_get(JUDGE_KV)
        if not picked or picked == "off":
            return None
        if picked == "use":
            return self.engine.model
        there = await self.on_pi()
        return picked if not there or self._on(picked, there) else None

    async def set_judge(self, name: str | None) -> None:
        """A model's name, "use" (the model in use) or "off"/None (no judge)."""
        await self.db.kv_set(JUDGE_KV, None if name in (None, "off") else name)
        await self._sync_judging()

    async def _sync_judging(self) -> None:
        """Daily lines are judged only by the model that writes them (swapping models per line is too slow)."""
        judge = await self.judge_model()
        self.lines.judging = judge is not None and judge == getattr(self.engine, "model", None)

    async def ready_models(self) -> list[str]:
        """🧪 The kept models that are really on the Pi (what /aitest can test)."""
        there = await self.on_pi()
        return [n for n in await self.kept() if not there or self._on(n, there)]

    async def _keep(self, names: list[str]) -> None:
        await self.db.kv_set(MODELS_KV, json.dumps(list(dict.fromkeys(names))))

    async def on_pi(self) -> dict[str, int]:
        """Model name -> its size on the SD card (empty if Ollama can't say)."""
        models = getattr(self.engine, "models", None)
        if models is None:
            return {}
        try:
            return await models()
        except Exception:
            return {}

    @staticmethod
    def _on(name: str, there: dict) -> bool:
        names = {k.lower() for k in there}
        return name.lower() in names or f"{name}:latest".lower() in names

    async def set_model(self, name: str | None) -> str:
        """✅ Use: put a model that's on the Pi in use (None = the default). The old one stays for 🧪 /aitest;
        the numbers start fresh, for a fair comparison. LookupError if it isn't downloaded (/aimodel <name>)."""
        old, new = self.engine.model, name or DEFAULT_MODEL
        if new == old:
            return new
        there = await self.on_pi()
        if there and not self._on(new, there):
            raise LookupError(new)
        kept = await self.kept()
        was_on = self.state in ("on", "downloading")
        if was_on:
            await self.turn_off()
        log.info("AI model: switching from %s to %s (both kept)", short_model(old), short_model(new))
        self.engine.model = new
        await self._keep([*kept, old, new])
        await self.db.kv_set("ai_model", new)
        await self.db.kv_set("ai_model_by", "aimodel")   # the boss's own pick: kept as it is
        await self._sync_judging()
        self.lines.stats = type(self.lines.stats)()
        self.lines.perf = AiPerf()
        if was_on:
            await self.turn_on()
        return new

    # ---- ⬇️ downloads: /aimodel <name> only downloads, one at a time, AI on or off ----

    async def downloading(self) -> list[str]:
        try:
            return json.loads(await self.db.kv_get(DOWNLOADS_KV) or "[]")
        except ValueError:
            return []

    async def add_model(self, name: str) -> int:
        """Download a model to try (the one in use stays). 0 = already on the Pi, else its place in line.
        NotEnoughSpace if a new download won't fit."""
        if self._on(name, await self.on_pi()):
            await self._keep([*await self.kept(), name])
            return 0
        line = await self.downloading()
        if name in line:
            return line.index(name) + 1
        if self.free_disk() < MIN_FREE:
            raise NotEnoughSpace(self.free_disk())
        line.append(name)
        await self.db.kv_set(DOWNLOADS_KV, json.dumps(line))
        log.info("AI model: %s added to the downloads (#%d)", short_model(name), len(line))
        self._start_downloads()
        return len(line)

    def _start_downloads(self) -> None:
        if self._downloads is None or self._downloads.done():
            self._downloads = asyncio.create_task(self._download_all(), name="ai-downloads")

    async def resume_downloads(self) -> None:
        """At startup: finish downloads a restart interrupted."""
        if await self.downloading():
            self._start_downloads()

    async def downloads_done(self) -> None:
        if self._downloads is not None:
            await self._downloads

    async def _download_all(self) -> None:
        while line := await self.downloading():
            name = line[0]
            try:
                await self.make_engine(name).pull(on_progress=self._tracker(name))
            except Exception as e:
                log.warning("AI model: couldn't download %s (%s)", short_model(name), type(e).__name__)
                await self._tell(f"🧠 Couldn't download {name}: {str(e)[:150]}\nCheck the name, or try another /aimodel.")
            else:
                await self._keep([*await self.kept(), name])
                size = (await self.on_pi()).get(name)
                about = f" ({_gb(size)})" if size else ""
                log.info("AI model: %s downloaded", short_model(name))
                await self._tell(f"🧠 {short_model(name)} is ready{about}. ✅ Use it in /aimodel, or 🧪 /aitest it.")
            self.progress.pop(name, None)
            line = await self.downloading()
            await self.db.kv_set(DOWNLOADS_KV, json.dumps([n for n in line if n != name]))

    def _tracker(self, name: str):
        """Ollama's download updates -> pochi-logs (every 10%) and self.progress (for /aimodel)."""
        from .ollama import PullLog, _json
        logger = PullLog(name)

        def feed(line: str) -> None:
            logger.feed(line)
            data = _json(line)
            total = data.get("total") or 0
            if data.get("digest") and total >= PullLog.BIG:
                self.progress[name] = (data.get("completed") or 0, total)

        return feed

    async def _tell(self, text: str) -> None:
        if self.notify:
            with contextlib.suppress(Exception):
                await self.notify(text)

    async def remove_model(self, name: str) -> bool:
        """🗑 Delete a kept model from the Pi (never the one in use)."""
        if name == self.engine.model:
            return False
        with contextlib.suppress(Exception):
            await self.engine.delete(name)
        await self._keep([n for n in await self.kept() if n != name])
        log.info("AI model: %s deleted from the Pi", short_model(name))
        return True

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
        from .writer import WRITES_IN
        if M.language not in WRITES_IN:
            lines.append("  Today's lines: off in Spanish (saved lines only)")
        else:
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


def _never_fits(size: int, total: int) -> bool:
    from .ram import why_not
    return (why_not(size, free=10 ** 15, total=total) or "").startswith("too big")


async def models_view(sw: AiSwitch) -> tuple[str, list]:
    """/aimodel: the models on the Pi, their size, which one writes her lines, and what to do next."""
    kept, there = await sw.kept(), await sw.on_pi()
    lines, rows = ["🧠 Models on the Pi"], []
    for i, name in enumerate(kept):
        size = there.get(name) or there.get(f"{name}:latest")
        about = _gb(size) if size else "not downloaded yet"
        if size and _never_fits(size, sw.total_ram()):
            about += " · ⚠️ too big for this Pi"
        mark = "✅" if name == sw.engine.model else "•"
        lines.append(f"{mark} {short_model(name)} · {about}")
        if name != sw.engine.model:
            rows.append([(f"✅ Use {short_model(name)[:22]}", f"aim:use:{i}"), ("🗑", f"aim:del:{i}")])
    waiting = await sw.downloading()
    for place, name in enumerate(waiting):
        done_total = sw.progress.get(name)
        if place == 0 and done_total and done_total[1]:
            done, total = done_total
            lines.append(f"⏳ {short_model(name)} · {done * 100 // total}% of {_gb(total)}")
        elif place == 0:
            lines.append(f"⏳ {short_model(name)} · downloading")
        else:
            lines.append(f"⏳ {short_model(name)} · waiting (#{place + 1})")
    lines += [f"💾 {_gb(sw.free_disk())} free", "",
              "🧪 /aitest: each one writes the same lines, side by side",
              "➕ /aimodel name: download another to try (ollama.com, or hf.co/… from Hugging Face)"]
    if waiting:
        rows.append([("🔄 Refresh", "aim:ref")])
    return "\n".join(lines), rows


async def judge_view(sw: AiSwitch) -> tuple[str, list]:
    """/aijudge: who reads /aitest's lines to check they make sense."""
    picked, judge, models = await sw.db.kv_get(JUDGE_KV), await sw.judge_model(), await sw.ready_models()
    if judge is None:
        now = "🚫 none (lines are kept on her checks alone)"
    elif picked == "use":
        now = f"{short_model(judge)} (the model in use)"
    else:
        now = short_model(judge)
    text = (f"⚖️ Judge: {now}\n\nThe judge reads every /aitest line and says if it means what it should, makes "
            "sense and sounds like her. Off by default: small models turned out to be harsh, unreliable judges.\n"
            "Her daily lines are judged only if the judge is the model in use.")
    buttons = [(f"{'✅' if picked not in (None, 'use') and m == judge else '⚖️'} {short_model(m)[:24]}", f"aij:{i}")
               for i, m in enumerate(models)]
    buttons += [("🧠 The model in use", "aij:use"), ("🚫 No judge", "aij:off")]
    from ..bot.buttons import pack
    return text, pack([[b] for b in buttons])
