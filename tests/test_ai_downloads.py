"""⬇️ /aimodel <name> only downloads: one at a time, in line, AI on or off, each ending with a message. The
model in use changes only with ✅ Use. (Before, each /aimodel switched models and cancelled the last download.)"""
import pytest

from pochi.ai.switch import DEFAULT_MODEL, AiSwitch, NotEnoughSpace, models_view
from pochi.ai.writer import AiLines

pytestmark = pytest.mark.anyio
GB = 1_000_000_000


@pytest.fixture
async def db(tmp_path):
    from pochi.storage.db import Database
    d = await Database.open(tmp_path / "d.db")
    yield d
    await d.close()


class Pi:
    """What Ollama has on the SD card, shared by every engine (like the real one)."""

    def __init__(self, fail=()):
        self.models, self.fail, self.pulls = {DEFAULT_MODEL: 2 * GB}, set(fail), []


class Engine:
    def __init__(self, pi, model=DEFAULT_MODEL):
        self.pi, self.model, self.url = pi, model, "http://x"

    async def available(self):
        return True

    async def has_model(self):
        return self.model.lower() in {m.lower() for m in self.pi.models}

    async def models(self):
        return dict(self.pi.models)

    async def pull(self, on_progress=None):
        self.pi.pulls.append(self.model)
        if self.model in self.pi.fail:
            raise OSError("pull model manifest: file does not exist")
        self.pi.models[self.model] = 2 * GB

    async def delete(self, name):
        self.pi.models.pop(name, None)

    async def unload(self):
        pass


def make(db, pi, free=50 * GB):
    told = []

    async def notify(text):
        told.append(text)

    eng = Engine(pi)
    sw = AiSwitch(db, eng, AiLines(eng), notify=notify, free_disk=lambda: free,
                  make_engine=lambda name: Engine(pi, name))
    return sw, told


async def test_adding_models_downloads_them_one_at_a_time_without_switching(db):
    pi = Pi()
    sw, told = make(db, pi)
    assert await sw.add_model("qwen3.5:4b") == 1                         # first in line
    assert await sw.add_model("gemma3:4b") == 2
    await sw.downloads_done()
    assert pi.pulls == ["qwen3.5:4b", "gemma3:4b"]
    assert sw.engine.model == DEFAULT_MODEL                               # the model in use didn't change
    assert await sw.kept() == [DEFAULT_MODEL, "qwen3.5:4b", "gemma3:4b"]
    assert sum("ready" in t for t in told) == 2


async def test_a_failed_download_is_dropped_and_the_boss_hears_why(db):
    pi = Pi(fail={"hf.co/nope/Model-GGUF:Q4_K_M"})
    sw, told = make(db, pi)
    await sw.add_model("hf.co/nope/Model-GGUF:Q4_K_M")
    await sw.downloads_done()
    assert await sw.kept() == [DEFAULT_MODEL]
    assert "file does not exist" in told[-1] and "Model-GGUF" in told[-1]


async def test_a_model_already_on_the_pi_is_just_added(db):
    pi = Pi()
    pi.models["gemma3:4b"] = GB
    sw, told = make(db, pi)
    assert await sw.add_model("gemma3:4b") == 0
    assert pi.pulls == [] and "gemma3:4b" in await sw.kept()


async def test_no_room_no_download(db):
    sw, _ = make(db, Pi(), free=3 * GB)
    with pytest.raises(NotEnoughSpace):
        await sw.add_model("big:7b")


async def test_the_same_model_twice_is_one_download(db):
    pi = Pi()
    sw, _ = make(db, pi)
    await sw.add_model("gemma3:4b")
    assert await sw.add_model("gemma3:4b") == 1
    await sw.downloads_done()
    assert pi.pulls == ["gemma3:4b"]


async def test_the_models_screen_shows_downloads_waiting(db):
    pi = Pi()
    sw, _ = make(db, pi)
    sw._start_downloads = lambda: None                                   # keep them waiting for this test
    await sw.add_model("qwen3.5:4b")
    text, _ = await models_view(sw)
    assert "⏳ qwen3.5:4b · downloading" in text


async def test_only_models_on_the_pi_can_be_put_in_use(db):
    sw, _ = make(db, Pi())
    with pytest.raises(LookupError):
        await sw.set_model("not-downloaded:1b")


async def test_the_test_only_offers_models_really_on_the_pi(db):
    pi = Pi()
    sw, _ = make(db, pi)
    await sw._keep([DEFAULT_MODEL, "never-downloaded:3b"])                # left over from the old /aimodel
    assert await sw.ready_models() == [DEFAULT_MODEL]


# --- 📶 progress: downloads in /aimodel, and /aitest's time left ----------------------------------------------

async def test_the_models_screen_shows_how_far_each_download_is(db):
    pi = Pi()
    sw, _ = make(db, pi)
    sw._start_downloads = lambda: None
    await sw.add_model("qwen3.5:4b")
    await sw.add_model("gemma3:4b")
    sw.progress["qwen3.5:4b"] = (1_150_000_000, 2_700_000_000)
    text, rows = await models_view(sw)
    assert "⏳ qwen3.5:4b · 42% of 2.7 GB" in text and "⏳ gemma3:4b · waiting (#2)" in text
    assert rows[-1] == [("🔄 Refresh", "aim:ref")]


async def test_download_progress_is_read_from_ollama_while_it_downloads(db):
    import json
    pi = Pi()
    seen = []

    class Feeding(Engine):
        async def pull(self, on_progress=None):
            on_progress(json.dumps({"status": "pulling", "digest": "sha256:a", "total": 2_000_000_000,
                                    "completed": 500_000_000}))
            seen.append(dict(sw.progress))
            self.pi.models[self.model] = 2 * GB

    sw, _ = make(db, pi)
    sw.make_engine = lambda name: Feeding(pi, name)
    await sw.add_model("qwen3.5:4b")
    await sw.downloads_done()
    assert seen[0]["qwen3.5:4b"] == (500_000_000, 2_000_000_000)
    assert "qwen3.5:4b" not in sw.progress                                 # done: nothing left to show


# --- ⚖️ /aijudge: the boss picks who judges /aitest -----------------------------------------------------------

async def test_there_is_no_judge_until_the_boss_picks_one(db):
    """⚖️ Small models made harsh, unreliable judges (they rejected good lines), so judging is off by default."""
    pi = Pi()
    pi.models["qwen"] = GB
    sw, _ = make(db, pi)
    assert await sw.judge_model() is None
    await sw.set_judge("qwen")
    assert await sw.judge_model() == "qwen"
    await sw.set_judge("use")
    assert await sw.judge_model() == DEFAULT_MODEL
    await sw.set_judge("off")
    assert await sw.judge_model() is None


async def test_a_picked_judge_that_was_deleted_means_no_judge(db):
    pi = Pi()
    pi.models["qwen"] = GB
    sw, _ = make(db, pi)
    await sw.set_judge("qwen")
    del pi.models["qwen"]
    assert await sw.judge_model() is None


async def test_daily_lines_are_judged_only_when_the_judge_is_the_model_in_use(db):
    pi = Pi()
    pi.models["qwen"] = GB
    sw, _ = make(db, pi)
    await sw.set_judge("qwen")
    assert sw.lines.judging is False                                        # another model: no swapping per line
    await sw.set_judge("use")
    assert sw.lines.judging is True
    await sw.set_judge("off")
    assert sw.lines.judging is False


async def test_the_judge_screen_marks_the_judge_and_offers_every_model_on_the_pi(db):
    from pochi.ai.switch import judge_view
    pi = Pi()
    pi.models["qwen"] = GB
    sw, _ = make(db, pi)
    await sw._keep([DEFAULT_MODEL, "qwen"])
    assert "⚖️ Judge: 🚫 none" in (await judge_view(sw))[0]
    await sw.set_judge("qwen")
    text, rows = await judge_view(sw)
    assert "⚖️ Judge: qwen" in text
    assert [b for row in rows for b in row] == [
        ("⚖️ Fiendish_LLAMA_3B", "aij:0"), ("✅ qwen", "aij:1"),
        ("🧠 The model in use", "aij:use"), ("🚫 No judge", "aij:off")]


async def test_a_judge_picked_before_it_went_off_by_default_is_dropped_once(db):
    """The boss picked Qwen3.5 as judge, then said the judge is a waste: that old pick must not linger."""
    pi = Pi()
    pi.models["qwen"] = GB
    sw, _ = make(db, pi)
    await db.kv_set("ai_judge", "qwen")                         # picked with the old /aijudge
    assert await sw.judge_model() is None
    await sw.set_judge("qwen")                                  # a pick made now is kept
    assert await sw.judge_model() == "qwen"
