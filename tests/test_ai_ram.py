"""🧠💾 RAM guard: a model may use at most half the Pi's memory, and 1.5 GB always stays free for Pochi herself
(downloads, ffmpeg). A model that doesn't fit is skipped with a reason, never left to crash the Pi."""
import pytest

from pochi.ai import bakeoff as B
from pochi.ai import ram
from pochi.ai.ollama import Ollama

pytestmark = pytest.mark.anyio
GB = 1_000_000_000


def test_a_model_that_fits():
    assert ram.why_not(2 * GB, free=6 * GB, total=8 * GB) is None


def test_too_big_for_this_pi_ever():
    assert "too big for this Pi" in ram.why_not(4 * GB, free=7 * GB, total=8 * GB)   # ~5 GB > half of 8


def test_not_enough_free_right_now():
    assert "free right now" in ram.why_not(2 * GB, free=3 * GB, total=8 * GB)       # 1.5 GB must stay free


def test_unknown_size_is_let_through():
    assert ram.why_not(0, free=1 * GB, total=8 * GB) is None


def test_ollama_is_asked_for_a_small_context_so_models_use_less_memory():
    sent = {}
    o = Ollama("http://x", "m")
    o._call = lambda path, body, timeout, method: sent.update(body or {}) or {"response": "hi"}
    import asyncio
    asyncio.run(o.generate("p"))
    assert sent["options"]["num_ctx"] == ram.CONTEXT


class Engine:
    def __init__(self, model, size):
        self.model, self.size, self.calls = model, size, 0

    async def has_model(self):
        return True

    async def models(self):
        return {self.model: self.size}

    async def generate(self, *a, **k):
        self.calls += 1
        return "ur #{pos} in line cutie 💕"

    async def unload(self):
        pass


async def test_the_bakeoff_skips_a_model_too_big_for_the_pi():
    engines = {"big": Engine("big", 6 * GB), "small": Engine("small", 2 * GB)}
    results = await B.run(["big", "small"], engines.get, keys=("QUEUED",), langs=("en",),
                          room=lambda size: ram.why_not(size, free=6 * GB, total=8 * GB))
    assert "too big for this Pi" in results[0].error and engines["big"].calls == 0
    assert results[1].lines and results[1].error is None


async def test_daily_writing_waits_when_the_pi_is_short_on_memory():
    from pochi.ai.writer import AiLines

    class Gen:
        calls = 0

        async def generate(self, *a, **k):
            Gen.calls += 1
            return "ur #{pos} in line cutie 💕"

    ai = AiLines(Gen(), keys=("QUEUED",))
    ai.enabled = True

    async def room():
        return "not enough memory free right now"

    ai.room = room
    assert await ai.fill_once() is False and Gen.calls == 0 and ai.held()


async def test_a_model_too_big_for_the_pi_is_never_turned_on(tmp_path):
    from pochi.ai.switch import AiSwitch
    from pochi.ai.writer import AiLines
    from pochi.storage.db import Database

    class Big:
        model = "huge:14b"

        async def available(self):
            return True

        async def has_model(self):
            return True

        async def models(self):
            return {"huge:14b": 9 * GB}

        async def ram(self):
            return 0

        async def unload(self):
            pass

    db = await Database.open(tmp_path / "r.db")
    told = []

    async def notify(text):
        told.append(text)

    sw = AiSwitch(db, Big(), AiLines(Big()), notify=notify, total_ram=lambda: 8 * GB)
    assert await sw.turn_on() == "too_big"
    assert sw.lines.enabled is False and "too big for this Pi" in sw.why_off
    await db.close()


async def test_the_models_screen_flags_models_too_big_for_this_pi(tmp_path):
    from pochi.ai.switch import AiSwitch, models_view
    from pochi.ai.writer import AiLines
    from pochi.storage.db import Database

    class E:
        model = "small"

        async def models(self):
            return {"small": 2 * GB, "huge": 9 * GB}

    db = await Database.open(tmp_path / "v.db")
    sw = AiSwitch(db, E(), AiLines(E()), total_ram=lambda: 8 * GB, free_disk=lambda: 50 * GB)
    await sw._keep(["small", "huge"])
    text, _ = await models_view(sw)
    assert "huge · 9.0 GB · ⚠️ too big for this Pi" in text and "small · 2.0 GB\n" in text
    await db.close()


async def test_the_test_waits_for_the_last_models_memory_to_come_back():
    """Qwen was skipped 'needs ~3.1 GB, 3.1 GB free' right after the previous model unloaded: the Pi frees the
    memory a few seconds later. The test waits (up to 30 s) before saying there isn't enough."""
    free = iter([2 * GB, 2 * GB, 6 * GB])
    waited = []

    async def sleep(s):
        waited.append(s)

    engines = {"small": Engine("small", 2 * GB)}
    [r] = await B.run(["small"], engines.get, keys=("QUEUED",), langs=("en",), sleep=sleep,
                      room=lambda size: ram.why_not(size, free=next(free), total=8 * GB))
    assert r.error is None and r.lines and len(waited) == 2


async def test_it_gives_up_after_waiting_if_memory_never_comes_back():
    async def sleep(s):
        pass

    engines = {"small": Engine("small", 2 * GB)}
    [r] = await B.run(["small"], engines.get, keys=("QUEUED",), langs=("en",), sleep=sleep,
                      room=lambda size: ram.why_not(size, free=2 * GB, total=8 * GB))
    assert "not enough memory" in r.error


async def test_too_big_ever_doesnt_wait():
    waited = []

    async def sleep(s):
        waited.append(s)

    engines = {"big": Engine("big", 6 * GB)}
    [r] = await B.run(["big"], engines.get, keys=("QUEUED",), langs=("en",), sleep=sleep,
                      room=lambda size: ram.why_not(size, free=7 * GB, total=8 * GB))
    assert "too big" in r.error and waited == []
