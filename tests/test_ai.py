"""🧠 The experimental AI: a small model writes fresh lines in each personality while Pochi is idle.
Every line it writes has to pass the same rules as the saved ones, or it's thrown away."""
import asyncio
import json

import pytest

from pochi.ai.writer import AiLines, check_line, clean, must_keep
from pochi.text import pochi

pytestmark = pytest.mark.anyio


class Engine:
    """Stands in for Ollama: answers with the next scripted reply."""

    def __init__(self, *replies, delay=0.0):
        self.replies, self.delay, self.prompts = list(replies), delay, []

    async def generate(self, prompt, system="", max_tokens=60, temperature=0.9, timeout=60):
        self.prompts.append((system, prompt))
        await asyncio.sleep(self.delay)
        return self.replies.pop(0) if self.replies else ""


# --- the rules ------------------------------------------------------------------------------------

def test_lines_must_keep_placeholders_commands_and_numbers():
    assert must_keep(pochi.LIVE_USAGE) >= {"/live"}
    assert check_line("ur #{pos} in line, hang on a sec~ ✨", "pochi", "QUEUED") is None
    assert check_line("ur next in line~", "pochi", "QUEUED") is not None                 # lost {pos}
    assert check_line("ur #{pos} in line, {time} uwu", "pochi", "QUEUED") is not None    # made one up
    assert check_line("ur #{pos} in line {", "pochi", "QUEUED") is not None              # broken braces
    assert check_line("send /live + a link (max 1:00) uwu", "pochi", "LIVE_USAGE") is not None   # dropped {max}
    assert check_line("send /live + a link, add 1:00 for less (max {max}) uwu 🔴", "pochi", "LIVE_USAGE") is None


def test_lines_keep_each_personality_and_the_house_rules():
    assert check_line("Ur #{pos} In Line", "pochi", "QUEUED") is not None                # Pochi is lowercase
    assert check_line("#{pos} in line, good girl", "pochi", "QUEUED") is not None         # banned
    assert check_line("#{pos} in line, fetching it 🐾", "pochi", "QUEUED") is not None     # no dog stuff
    assert check_line("#{pos} in line >_<", "pochi", "QUEUED") is not None
    assert check_line("#{pos} in line, see https://x.com", "pochi", "QUEUED") is not None  # no links
    assert check_line("#{pos} " + "a" * 200, "pochi", "QUEUED") is not None               # too long
    assert check_line(pochi.QUEUED[0], "pochi", "QUEUED") is not None                     # a copy isn't new
    assert check_line("ur #{pos} in line, almost there~ ♡", "pochi", "QUEUED") is None


def test_model_output_is_cleaned_up():
    assert clean('  "ur #{pos} in line~"\n\nHere is another one') == "ur #{pos} in line~"
    assert clean("- Message: ur #{pos} in line") == "ur #{pos} in line"
    assert clean("") == ""


# --- writing lines ahead ----------------------------------------------------------------------------

async def test_writes_lines_and_hands_them_out():
    ai = AiLines(Engine("ur #{pos} in line, brb~ ✨"), personas=("pochi",), keys=("QUEUED",), rng=lambda: 0.0)
    ai.enabled = True
    assert await ai.fill_once() is True
    assert ai.take("pochi", "QUEUED") == "ur #{pos} in line, brb~ ✨"
    assert ai.stats.written == 1 and ai.stats.rejected == 0


async def test_bad_lines_are_thrown_away_and_counted():
    ai = AiLines(Engine("ur next~", "ur #{pos} in line 😳"), personas=("pochi",), keys=("QUEUED",))
    ai.enabled = True
    await ai.fill_once()
    await ai.fill_once()
    assert ai.take("pochi", "QUEUED") is None
    assert ai.stats.rejected == 2 and ai.stats.written == 0


async def test_nothing_handed_out_while_off_or_for_normal():
    ai = AiLines(Engine("ur #{pos} in line~"), personas=("pochi",), keys=("QUEUED",))
    ai.enabled = True
    await ai.fill_once()
    ai.enabled = False
    assert ai.take("pochi", "QUEUED") is None
    ai.enabled = True
    assert ai.take("normal", "QUEUED") is None                   # Normal stays plain
    assert ai.take("pochi", "WELCOME") is None                   # instructions stay as written


async def test_the_prompt_shows_the_meaning_and_examples():
    eng = Engine("ur #{pos} in line, almost there~ ♡")
    ai = AiLines(eng, personas=("pochi",), keys=("QUEUED",))
    ai.enabled = True
    await ai.fill_once()
    system, prompt = eng.prompts[0]
    assert "lowercase" in system.lower() and "{pos}" in prompt
    assert any(line in prompt for line in pochi.QUEUED)


async def test_messages_use_an_ai_line_when_there_is_one():
    from pochi.text import messages as M
    rolls = iter([0.1, 0.9])
    ai = AiLines(Engine("ur #{pos} in line, brb~ ✨"), personas=("pochi",), keys=("QUEUED",), rng=lambda: next(rolls))
    ai.enabled = True
    await ai.fill_once()
    M.ai = ai
    try:
        with M.speaking("pochi"):
            assert M.queue_message(2, None, 0) == "ur #2 in line, brb~ ✨"
            assert M.queue_message(3, None, 0) == pochi.QUEUED[0].format(pos=3)   # this time a saved line
    finally:
        M.ai = None


async def test_a_status_line_stays_the_same_for_the_whole_job():
    from pochi.bot.status import stage_text
    from pochi.text import messages as M
    ai = AiLines(Engine("grabbing it rn uwu ✨", "on it~ 💕"), personas=("pochi",), keys=("DOWNLOADING",),
                 rng=lambda: 0.0)
    ai.enabled = True
    await ai.fill_once()
    await ai.fill_once()
    M.ai = ai
    try:
        with M.speaking("pochi"):
            first = stage_text("downloading", seed="J1")
            assert stage_text("downloading", seed="J1") == first     # progress updates keep it
            assert stage_text("downloading", seed="J2") in ("grabbing it rn uwu ✨", "on it~ 💕")   # today's lines
    finally:
        M.ai = None


# --- more rules ---------------------------------------------------------------------------------------


# --- the 🧠 Boss switch -------------------------------------------------------------------------------

class Ollama(Engine):
    def __init__(self, installed=True, has_model=True, pull_delay=0.0):
        super().__init__()
        self.installed, self.model_there, self.pull_delay, self.unloaded = installed, has_model, pull_delay, 0

    async def available(self):
        return self.installed

    async def has_model(self):
        return self.model_there

    async def pull(self, on_progress=None):
        await asyncio.sleep(self.pull_delay)
        self.model_there = True

    async def unload(self):
        self.unloaded += 1


@pytest.fixture
async def db(tmp_path):
    from pochi.storage.db import Database
    d = await Database.open(tmp_path / "ai.db")
    yield d
    await d.close()


async def test_switching_on_and_off(db):
    from pochi.ai.switch import AiSwitch
    from pochi.text import messages as M
    eng = Ollama()
    sw = AiSwitch(db, eng, AiLines(eng))
    assert await sw.turn_on() == "on" and sw.on and M.ai is sw.lines and sw.lines.enabled
    assert await AiSwitch(db, eng, AiLines(eng)).wanted()            # remembered across restarts
    await sw.turn_off()
    assert not sw.on and M.ai is None and eng.unloaded == 1          # RAM freed right away
    assert not await sw.wanted()


async def test_first_time_downloads_the_model_then_says_so(db):
    from pochi.ai.switch import AiSwitch
    from pochi.text import messages as M
    said = []

    async def notify(text):
        said.append(text)
    eng = Ollama(has_model=False, pull_delay=0.01)
    sw = AiSwitch(db, eng, AiLines(eng), notify=notify)
    assert await sw.turn_on() == "downloading" and not sw.on
    await asyncio.sleep(0.05)
    assert sw.on and said and "ready" in said[0]
    await sw.turn_off()
    assert M.ai is None


async def test_without_the_ai_engine_it_stays_off_and_says_how_to_add_it(db):
    from pochi.ai.switch import AiSwitch
    sw = AiSwitch(db, Ollama(installed=False), AiLines(Engine()))
    assert await sw.turn_on() == "missing" and not sw.on and not await sw.wanted()
    assert "install" in sw.summary().lower()


async def test_boss_page_shows_the_ai_row():
    from pochi.bot.prefs import boss_view
    text, rows = boss_view(40, 3, ai="on", ai_summary="12 written · 8% rejected")
    assert ("🧠 AI (experimental)  🟢", "ai:toggle") in [b for row in rows for b in row]
    assert "12 written" in text
    _, rows = boss_view(40, 3, ai="on")
    assert not any(d == "ai:model" for row in rows for _, d in row)     # one model; others via /aimodel
    _, rows = boss_view(40, 3, ai="downloading")
    assert ("🧠 AI (experimental)  ⏳", "ai:toggle") in [b for row in rows for b in row]


# --- chatting, deeper -----------------------------------------------------------------------------


# --- the AI dashboard and the model button ----------------------------------------------------------

class Measured(Ollama):
    def __init__(self, **kw):
        super().__init__(**kw)
        self.model, self.deleted, self.ram_bytes = "gemma3:1b", [], 1_100_000_000

    async def ram(self):
        return self.ram_bytes

    async def delete(self, name):
        self.deleted.append(name)


async def test_dashboard_shows_model_ram_uptime_and_speed(db):
    from pochi.ai.switch import AiSwitch
    now = [1000.0]
    eng = Measured()
    sw = AiSwitch(db, eng, AiLines(eng), clock=lambda: now[0], free_ram=lambda: 3_400_000_000)
    await sw.turn_on()
    sw.lines.stats.written, sw.lines.stats.rejected, sw.lines.stats.seconds = 9, 1, 23.0
    now[0] += 2 * 3600 + 13 * 60
    text = await sw.dashboard()
    for bit in ("gemma3:1b", "1.1 GB", "3.4 GB free", "2h 13m", "9 written", "10% rejected", "2.3 s",
                "once a day", "next quiet moment"):
        assert bit in text, bit
    assert all(len(line) <= 40 for line in text.splitlines())          # fits a phone
    eng.ram_bytes = 0
    assert "asleep" in await sw.dashboard()                             # unloaded after idle minutes


async def test_one_model_and_aimodel_to_try_others(db):
    """Fiendish LLAMA 3B by default; /aimodel <name> tries another (the old one is kept, for 🧪 /aitest),
    /aimodel default goes back. Remembered across restarts."""
    from pochi.ai.switch import DEFAULT_MODEL, AiSwitch, short_model
    assert DEFAULT_MODEL == "hf.co/SicariusSicariiStuff/Fiendish_LLAMA_3B_GGUF:Q4_K_M"
    assert short_model(DEFAULT_MODEL) == "Fiendish_LLAMA_3B"
    eng = Measured()
    eng.model = DEFAULT_MODEL
    sw = AiSwitch(db, eng, AiLines(eng))
    await sw.turn_on()
    sw.lines.stats.written = 5
    assert await sw.set_model("gemma3:1b") == "gemma3:1b" == eng.model
    assert eng.deleted == [] and sw.on                                  # old one kept, still on
    assert await sw.kept() == [DEFAULT_MODEL, "gemma3:1b"]
    assert sw.lines.stats.written == 0                                  # fresh numbers for a fair comparison
    sw2 = AiSwitch(db, Measured(), AiLines(Engine()))
    await sw2.restore()
    assert sw2.engine.model == "gemma3:1b"                              # remembered across restarts
    assert await sw2.set_model(None) == DEFAULT_MODEL                   # /aimodel alone: back to the default


def test_aimodel_only_takes_a_model_name():
    from pochi.ai.switch import valid_model
    assert valid_model("hf.co/someone/Some_Model-GGUF:Q4_K_M") and valid_model("llama3.2:3b")
    assert not valid_model("rm -rf /") and not valid_model("x" * 200) and not valid_model("a;b")


def test_free_ram_reads_the_pi():
    from pochi.ai.switch import free_ram
    import pathlib, tempfile
    p = pathlib.Path(tempfile.mkdtemp()) / "meminfo"
    p.write_text("MemTotal:       8000000 kB\nMemAvailable:   3400000 kB\n")
    assert free_ram(p) == 3_481_600_000


# --- knowing what she does --------------------------------------------------------------------------


# --- language, from your chat --------------------------------------------------------------------------


# --- who she is vs how she talks ---------------------------------------------------------------------


def test_thinking_models_answer_without_thinking_out_loud():
    """Qwen 3 / 3.5 'think' before answering: switched off (slow), and any stray thinking is cut out."""
    import asyncio as aio
    from pochi.ai.ollama import Ollama as Real
    sent = {}

    async def fake_req(path, body=None, timeout=30, method=None):
        sent.update(body or {})
        return {"response": "ok"}
    eng = Real(model="qwen3:1.7b")
    eng._req = fake_req
    aio.run(eng.generate("hi"))
    assert sent["think"] is False
    assert clean("<think>hmm let me see</think>\nur #{pos} in line~") == "ur #{pos} in line~"


# --- CPU and response times in pochi-logs --------------------------------------------------------------

def test_cpu_percent_comes_from_the_pi():
    from pochi.ai.perf import cpu_percent, read_cpu
    import pathlib, tempfile
    p = pathlib.Path(tempfile.mkdtemp()) / "stat"
    p.write_text("cpu  100 0 100 800 0 0 0 0 0 0\ncpu0 1 2 3 4\n")
    assert read_cpu(p) == (200, 1000)                         # busy, total
    assert cpu_percent((200, 1000), (350, 1200)) == 75        # 150 busy of 200 more


def test_perf_keeps_averages_per_kind():
    from pochi.ai.perf import AiPerf
    perf = AiPerf()
    perf.record("chat", 6.0, 80)
    perf.record("chat", 4.0, 60)
    assert perf.avg("chat") == (5.0, 70, 2)
    assert perf.avg("lines") == (0.0, 0, 0)


async def test_line_writing_logs_a_summary_every_twenty(caplog):
    import logging
    eng = Engine(*["ur #{pos} in line " + "~" * i for i in range(1, 25)])
    ai = AiLines(eng, personas=("pochi",), keys=("QUEUED",), cpu=lambda: (0, 0))
    ai.enabled = True
    import pochi.ai.writer as w
    w.DAILY = 50
    try:
        with caplog.at_level(logging.INFO):
            for _ in range(21):
                await ai.fill_once()
    finally:
        w.DAILY = 3
    summaries = [r.getMessage() for r in caplog.records if "lines written" in r.getMessage()]
    assert len(summaries) == 1 and "20 lines written (20 kept)" in summaries[0]


# --- chat comes first, and gets a minute -----------------------------------------------------------


async def test_writer_loop_skips_while_held():
    eng = Engine("x")
    lines = AiLines(eng)
    lines.enabled = True
    lines.hold(60)
    stop = asyncio.Event()
    task = asyncio.create_task(lines.loop(stop))
    await asyncio.sleep(0.05)
    stop.set()
    await task
    assert eng.prompts == []


# --- her voice: sweet, a little dramatic, never "pa'" ------------------------------------------------

async def test_pochi_never_says_pa():
    from pochi.ai import writer
    line = writer.clean("mándame un link pa' bajarlo y pa' que lo veas ✨")
    assert "pa'" not in line and "para bajarlo" in line and "para que" in line


async def test_pochi_is_sweet_not_bratty():
    from pochi.ai import writer
    assert "bratty" not in writer.PROFILES["pochi"] and "sweet" in writer.PROFILES["pochi"]


# --- a message the model keeps getting wrong doesn't keep the Pi busy forever -----------------------

async def test_a_message_that_keeps_failing_rests_and_the_writer_goes_idle():
    clock = [0.0]
    eng = Engine("this line forgets its placeholder")          # always fails the check for QUEUED ({pos})
    ai = AiLines(eng, personas=("pochi",), keys=("QUEUED",), clock=lambda: clock[0])
    ai.enabled = True
    tries = 0
    while await ai.fill_once():
        tries += 1
        assert tries < 10, "kept retrying forever"
    assert tries == 3                                            # three tries, then it rests
    clock[0] += 5 * 3600
    assert not await ai.fill_once()                              # still resting
    clock[0] += 3600 + 1
    assert await ai.fill_once()                                  # six hours later: one more go


async def test_a_good_line_clears_the_strikes():
    clock = [0.0]
    eng = Engine("nope", "nope", "ur #{pos} in line, almost there~ ♡", "nope", "nope", "nope")
    ai = AiLines(eng, personas=("pochi",), keys=("QUEUED",), clock=lambda: clock[0])
    ai.enabled = True
    await ai.fill_once(); await ai.fill_once()                   # two strikes
    await ai.fill_once()                                         # a good one: strikes reset
    await ai.fill_once(); await ai.fill_once()                   # two more
    assert await ai.fill_once() is True                          # still trying (2 strikes, not 4)


# --- she writes only while idle, and stops the moment she's needed -----------------------------------

async def test_writer_waits_five_quiet_minutes_after_any_activity():
    from pochi.ai.writer import IDLE_S
    clock = [0.0]
    ai = AiLines(Engine("hi"), personas=("pochi",), keys=("QUEUED",), clock=lambda: clock[0])
    ai.poke()
    assert IDLE_S == 300 and ai.held()
    clock[0] += IDLE_S - 1
    assert ai.held()
    clock[0] += 2
    assert not ai.held()


class Store:
    def __init__(self):
        self.kv = {}

    async def kv_get(self, k):
        return self.kv.get(k)

    async def kv_set(self, k, v):
        self.kv[k] = v


async def test_a_restart_or_update_does_not_restart_the_quiet_timer():
    """The last download was 4 minutes before /update: she starts writing 1 minute after coming back."""
    from pochi.ai.writer import IDLE_S
    store, wall, clock = Store(), [10_000.0], [0.0]
    ai = AiLines(Engine(), store=store, wall=lambda: wall[0], clock=lambda: clock[0])
    ai.poke()
    await ai.save_quiet()
    wall[0] += 4 * 60                                            # 4 min later: /update restarts her
    again = AiLines(Engine(), store=store, wall=lambda: wall[0], clock=lambda: 0.0)
    await again.load()
    assert again.held()
    assert abs(again._quiet_until - (IDLE_S - 4 * 60)) < 1      # only the minute that's left


async def test_after_a_long_quiet_spell_a_restart_lets_her_write_right_away():
    store, wall = Store(), [10_000.0]
    ai = AiLines(Engine(), store=store, wall=lambda: wall[0])
    ai.poke()
    await ai.save_quiet()
    wall[0] += 3600
    again = AiLines(Engine(), store=store, wall=lambda: wall[0])
    await again.load()
    assert not again.held()


async def test_a_line_in_progress_is_dropped_when_a_download_starts():
    busy = [False]
    eng = Engine("#{pos} in line uwu", delay=5)                # a slow model
    ai = AiLines(eng, personas=("pochi",), keys=("QUEUED",))
    ai.enabled = True
    asyncio.get_running_loop().call_later(0.2, lambda: busy.__setitem__(0, True))
    t0 = asyncio.get_running_loop().time()
    assert await ai._write_unless_busy(lambda: busy[0]) is None
    assert asyncio.get_running_loop().time() - t0 < 2          # didn't wait for the model to finish
    assert not ai.ready[("pochi", "QUEUED")] and ai.stats.written == 0


async def test_a_message_mid_line_also_stops_it():
    ai = AiLines(Engine("#{pos} in line uwu", delay=5), personas=("pochi",), keys=("QUEUED",))
    ai.enabled = True
    asyncio.get_running_loop().call_later(0.2, ai.poke)
    assert await ai._write_unless_busy(lambda: False) is None


async def test_quiet_pi_writes_normally():
    ai = AiLines(Engine("#{pos} in line, pochi is on it uwu"), personas=("pochi",), keys=("QUEUED",))
    ai.enabled = True
    assert await ai._write_unless_busy(lambda: False) is True
    assert ai.stats.written == 1


# --- once a day: a fresh batch of lines, used all day, then the model sleeps --------------------------

class Kv:
    def __init__(self):
        self.data = {}

    async def kv_get(self, key):
        return self.data.get(key)

    async def kv_set(self, key, value):
        self.data[key] = value


def daily(eng, day, store=None, mix=lambda: 0.0):
    ai = AiLines(eng, personas=("pochi",), keys=("QUEUED",), today=lambda: day[0], store=store, rng=mix)
    ai.enabled = True
    return ai


async def test_one_batch_a_day_then_nothing_until_tomorrow():
    from pochi.ai.writer import DAILY
    day = ["2026-12-16"]
    eng = Engine(*[f"ur #{{pos}} in line, take {i}~ ✨" for i in range(10)])
    ai = daily(eng, day)
    assert ai.due()
    while await ai.fill_once():
        pass
    await ai.finish_day()
    assert len(ai.ready[("pochi", "QUEUED")]) == DAILY == 3
    assert not ai.due() and len(eng.prompts) == 3              # done for today
    day[0] = "2026-12-17"
    assert ai.due()                                            # tomorrow: a new batch


async def test_a_new_day_replaces_yesterdays_lines():
    day = ["2026-12-16"]
    ai = daily(Engine(*[f"ur #{{pos}} in line, take {i}~ ✨" for i in range(10)]), day)
    while await ai.fill_once():
        pass
    old = list(ai.ready[("pochi", "QUEUED")])
    day[0] = "2026-12-17"
    await ai.fill_once()
    assert list(ai.ready[("pochi", "QUEUED")]) != old and len(ai.ready[("pochi", "QUEUED")]) == 1


async def test_todays_lines_are_reused_all_day_mixed_with_the_saved_ones():
    rolls = iter([0.1, 0.9, 0.1, 0.1])
    ai = daily(Engine("ur #{pos} in line, brb~ ✨"), ["2026-12-16"], mix=lambda: next(rolls))
    await ai.fill_once()
    assert ai.take("pochi", "QUEUED") == "ur #{pos} in line, brb~ ✨"
    assert ai.take("pochi", "QUEUED") is None                  # this time a saved line
    assert ai.take("pochi", "QUEUED") == "ur #{pos} in line, brb~ ✨"   # not used up
    assert ai.take("pochi", "QUEUED") == "ur #{pos} in line, brb~ ✨"


async def test_the_batch_survives_a_restart_and_isnt_written_twice():
    kv, day = Kv(), ["2026-12-16"]
    ai = daily(Engine(*[f"ur #{{pos}} in line, take {i}~ ✨" for i in range(10)]), day, store=kv)
    while await ai.fill_once():
        pass
    await ai.finish_day()
    again = daily(Engine(), day, store=kv)                     # Pochi restarted (an /update)
    await again.load()
    assert not again.due() and len(again.ready[("pochi", "QUEUED")]) == 3
    day[0] = "2026-12-17"
    assert again.due()


async def test_the_model_sleeps_after_the_batch():
    class Sleepy(Engine):
        unloaded = 0

        async def unload(self):
            self.unloaded += 1
    eng = Sleepy()
    ai = AiLines(eng, personas=("pochi",), keys=("QUEUED",), today=lambda: "2026-12-16")
    ai.enabled = True
    await ai.finish_day()
    assert eng.unloaded


async def test_the_loop_writes_the_batch_then_stops_for_the_day():
    day = ["2026-12-16"]
    eng = Engine(*[f"ur #{{pos}} in line, take {i}~ ✨" for i in range(10)])
    ai = daily(eng, day)
    stop = asyncio.Event()
    task = asyncio.create_task(ai.loop(stop))
    for _ in range(100):
        await asyncio.sleep(0.05)
        if not ai.due():
            break
    stop.set()
    await task
    assert not ai.due() and len(eng.prompts) == 3


# --- pochi-logs shows the model downloading and switching -------------------------------------------

def test_model_download_progress_is_logged_every_10_percent(caplog):
    import json
    import logging
    from pochi.ai.ollama import PullLog
    pl = PullLog("qwen2.5:1.5b")
    lines = [{"status": "pulling manifest"},
             {"status": "pulling aaa", "digest": "sha256:aaa", "total": 1_000_000_000, "completed": 0},
             {"status": "pulling aaa", "digest": "sha256:aaa", "total": 1_000_000_000, "completed": 60_000_000},
             {"status": "pulling aaa", "digest": "sha256:aaa", "total": 1_000_000_000, "completed": 120_000_000},
             {"status": "pulling aaa", "digest": "sha256:aaa", "total": 1_000_000_000, "completed": 130_000_000},
             {"status": "pulling aaa", "digest": "sha256:aaa", "total": 1_000_000_000, "completed": 600_000_000},
             {"status": "pulling aaa", "digest": "sha256:aaa", "total": 1_000_000_000, "completed": 1_000_000_000},
             {"status": "pulling bbb", "digest": "sha256:bbb", "total": 500, "completed": 500},   # tiny part
             {"status": "verifying sha256 digest"}, {"status": "writing manifest"}, {"status": "success"}]
    with caplog.at_level(logging.INFO, logger="pochi.ai.ollama"):
        for line in lines:
            pl.feed(json.dumps(line))
        pl.feed("not json")
    assert [r.getMessage() for r in caplog.records] == [
        "AI model qwen2.5:1.5b: pulling manifest",
        "AI model qwen2.5:1.5b: downloading 0% (0.0 of 1.0 GB)",
        "AI model qwen2.5:1.5b: downloading 10% (0.1 of 1.0 GB)",
        "AI model qwen2.5:1.5b: downloading 60% (0.6 of 1.0 GB)",
        "AI model qwen2.5:1.5b: downloading 100% (1.0 of 1.0 GB)",
        "AI model qwen2.5:1.5b: verifying sha256 digest",
        "AI model qwen2.5:1.5b: writing manifest",
        "AI model qwen2.5:1.5b: downloaded"]


async def test_changing_the_model_is_logged(db, caplog):
    import logging
    from pochi.ai.switch import DEFAULT_MODEL, AiSwitch
    eng = Ollama()
    eng.model = DEFAULT_MODEL

    async def delete(name):
        pass
    eng.delete = delete
    sw = AiSwitch(db, eng, AiLines(eng))
    with caplog.at_level(logging.INFO, logger="pochi.ai.switch"):
        await sw.set_model("gemma3:1b")
    assert "AI model: switching from Fiendish_LLAMA_3B to gemma3:1b (both kept)" in caplog.messages


def test_lines_are_english_with_at_most_a_little_japanese():
    """Once the model answered in Chinese (打包好了…). English only; a Japanese word or kaomoji is cute."""
    assert check_line("打包好了，准备让大点 😊", "pochi", "SENDING") is not None
    assert check_line("ur video is ready, 打包好了 pochi did it 😊", "pochi", "SENDING") is not None   # han, no kana
    assert check_line("готово, отправляю 💕", "pochi", "SENDING") is not None
    assert check_line("sending it ur way, arigatou ありがと~ 💕", "pochi", "SENDING") is None
    assert check_line("sending it ur way rn~ (｡•̀ᴗ-)✧", "pochi", "SENDING") is None


def test_the_model_is_told_to_write_in_english():
    from pochi.ai.writer import PROFILES
    assert "English" in PROFILES["pochi"] and "Chinese" in PROFILES["pochi"]


async def test_the_boss_can_see_every_phrase_in_use():
    from pochi.ai.writer import phrases_text
    kv, day = Kv(), ["2026-12-16"]
    ai = daily(Engine(*[f"ur #{{pos}} in line, take {i}~ ✨" for i in range(10)]), day, store=kv)
    while await ai.fill_once():
        pass
    text = phrases_text(ai)
    assert "QUEUED" in text and "ur #{pos} in line, take 0~ ✨" in text and text.count("take") == 3
    assert ai.count() == 3


async def test_new_phrases_now_and_remove_them():
    """🔄 throws today's away and writes fresh ones as soon as Pochi is free; 🗑 removes them until tomorrow."""
    kv, day = Kv(), ["2026-12-16"]
    ai = daily(Engine(*[f"ur #{{pos}} in line, take {i}~ ✨" for i in range(20)]), day, store=kv)
    while await ai.fill_once():
        pass
    await ai.finish_day()
    ai.hold(600)
    await ai.refresh()
    assert ai.count() == 0 and ai.due() and not ai.held()          # writes again right away
    assert json.loads(await kv.kv_get("ai_lines"))["lines"] == []
    while await ai.fill_once():
        pass
    await ai.remove_all()
    assert ai.count() == 0 and not ai.due()                        # back to the saved lines until tomorrow
    assert ai.take("pochi", "QUEUED") is None


async def test_the_phrases_screen_is_short_with_three_buttons():
    from pochi.ai.writer import phrases_view
    day = ["2026-12-16"]
    ai = daily(Engine(*[f"ur #{{pos}} in line, take {i}~ ✨" for i in range(10)]), day)
    while await ai.fill_once():
        pass
    text, rows = phrases_view(ai)
    assert text.startswith("🧠 AI phrases") and "3 in use today" in text and len(text.splitlines()) <= 9
    assert [d for r in rows for _, d in r] == ["ph:all", "ph:new", "ph:del"]
    ai.enabled = False
    text, rows = phrases_view(ai)
    assert "off" in text and "/settings" in text and rows == []


async def test_new_ones_now_really_means_now():
    """After 🔄, chatting with Pochi (even the boss's own taps) doesn't hold the writer back; downloads still do."""
    day = ["2026-12-16"]
    ai = daily(Engine(*[f"ur #{{pos}} in line, take {i}~ ✨" for i in range(20)]), day)
    await ai.refresh()
    ai.poke()                                   # a message comes in
    assert not ai.held()
    while await ai.fill_once():
        pass
    await ai.finish_day()
    ai.poke()                                   # batch done: back to the normal quiet rule
    assert ai.held()


def test_guardrails_for_her_flirty_voice():
    """Flirty, never sexual; at most 3 emojis; never 😳 or 💋; never shouting."""
    assert check_line("ur #{pos} in line cutie 😭💀🤡🫪", "pochi", "QUEUED") is not None     # 4 emojis
    assert check_line("ur #{pos} in line cutie 😭💀🤡", "pochi", "QUEUED") is None
    assert check_line("ur #{pos} in line 😳", "pochi", "QUEUED") is not None
    assert check_line("ur #{pos} in line 💋", "pochi", "QUEUED") is not None
    assert check_line("ur #{pos} in line, u look so sexy rn", "pochi", "QUEUED") is not None
    assert check_line("ur #{pos} in line (｡•̀ᴗ-)✧ ( ˶ˆᗜˆ˵ ) 💕", "pochi", "QUEUED") is None    # kaomoji don't count


def test_her_saved_lines_follow_the_same_guardrails():
    from pochi.ai.writer import emoji_count, NEVER
    for key, value in vars(pochi).items():
        if not key.isupper() or not isinstance(value, (tuple, str)):
            continue
        for line in (value if isinstance(value, tuple) else (value,)):
            assert not any(n in line for n in NEVER), (key, line)
            assert emoji_count(line) <= 3, (key, line)


async def test_the_old_built_in_models_move_to_the_new_default(db):
    """The Pi had qwen2.5:1.5b picked: after the update it's on Fiendish LLAMA, and the old one is deleted."""
    from pochi.ai.switch import DEFAULT_MODEL, AiSwitch
    await db.kv_set("ai_model", "qwen2.5:1.5b")
    eng = Measured()
    sw = AiSwitch(db, eng, AiLines(Engine()))
    await sw.restore()
    assert eng.model == DEFAULT_MODEL and "qwen2.5:1.5b" in eng.deleted
    assert await db.kv_get("ai_model") == DEFAULT_MODEL
    await db.kv_set("ai_model", "hf.co/someone/Tried-This:Q4_K_M")   # one the boss chose with /aimodel stays
    eng2 = Measured()
    await AiSwitch(db, eng2, AiLines(Engine())).restore()
    assert eng2.model == "hf.co/someone/Tried-This:Q4_K_M"


# --- ✍️ spelling: a small model misspells ("agn", "wudnt", "notitin'"); those lines never reach anyone ----------

def test_misspelled_lines_are_thrown_away():
    from pochi.ai.writer import check_line
    assert "misspelled" in check_line("rn this one wudnt fit, sowwy cutie 😭", "pochi", "NOT_FOUND")
    assert "misspelled" in check_line("try agn cutie, wass good 💀", "pochi", "NOT_FOUND")
    assert "misspelled" in check_line("dat file has zero vid 😭", "pochi", "NOT_FOUND")       # textspeak, not her


def test_her_own_slang_and_real_words_are_fine():
    from pochi.ai.words import unknown
    assert unknown("omg sowwy pookie, lemme try that again rn, i'm gonna get it 4 u 💕") == []
    assert unknown("no worries bae, instagram's being lazy, u'll get it in 2 min (｡•̀ᴗ-)✧") == []
    assert unknown("shouldn't, didn't, worries, distractions, entertained, babes") == []


def test_garbled_emoji_is_thrown_away():
    from pochi.ai.writer import check_line
    assert check_line("nope, no channels yet ðŸ˜‰ cutie", "pochi", "NOT_FOUND") == "garbled text"


def test_rn_is_not_sprinkled_everywhere():
    from pochi.ai.writer import check_line
    assert check_line("rn didn't work rn, try again cutie 💀", "pochi", "NOT_FOUND") == "too many rn"
    assert check_line("hey cutie! nothing there 😊 rn", "pochi", "NOT_FOUND") == "stray rn"


def test_a_short_misspelling_doesnt_pass_as_a_word_with_an_ending():
    from pochi.ai.words import unknown
    assert unknown("no vid in ther 🤡") == ["ther"]


def test_babe_is_retired_for_pookie_bae_and_bby():
    from pochi.ai.writer import check_line
    from pochi.text import messages as M
    assert check_line("can't find it babe, it's private or deleted 🥺", "pochi", "NOT_FOUND") == "babe"
    assert check_line("can't find it bae, it's private or deleted 🥺", "pochi", "NOT_FOUND") is None
    saved = [l for k, v in vars(M.PERSONAS["pochi"]).items() if k.isupper() and isinstance(v, tuple) for l in v]
    assert not any("babe" in l for l in saved)


# --- 💅 gen z: more pet names, slang, emojis and kaomoji -----------------------------------------------------

NEW_NAMES = ("bestie", "sweetie", "cutiepie", "hun", "cupcake", "pookie")
NEW_KAOMOJI = ("ε(´｡•᎑•`)っ", "( ˘͈ ᵕ ˘͈♡)", "(˶ᵔ ᵕ ᵔ˶)", "( ͠° ͟ʖ ͡°)", "(◡ ‿ ◡ .)")


def test_gen_z_slang_and_names_are_spelled_right():
    from pochi.ai.words import unknown
    assert unknown("ngl bestie it's lowkey sus fr, no cap, i'm delulu, cutiepie hun cupcake sweetie slay") == []


def test_new_kaomoji_are_allowed_and_dont_count_as_emojis():
    from pochi.ai.writer import check_line, emoji_count
    for k in NEW_KAOMOJI:
        assert check_line(f"it's private or deleted bestie {k} 💕", "pochi", "NOT_FOUND") is None, k
    assert emoji_count("( ˘͈ ᵕ ˘͈♡) 💕") == 1


def test_her_saved_lines_use_the_new_names_kaomoji_and_emojis():
    from pochi.text import messages as M
    saved = " ".join(l for k, v in vars(M.PERSONAS["pochi"]).items() if k.isupper() and isinstance(v, tuple)
                     for l in v)
    for x in (*NEW_NAMES, *NEW_KAOMOJI, "🫠", "🫶", "💅", "🗿", "🥹"):
        assert x in saved, x
    from pochi.ai.writer import PROFILES
    assert all(n in PROFILES["pochi"] for n in NEW_NAMES) and "🫶" in PROFILES["pochi"]


def test_one_slang_word_per_line_so_she_never_sounds_like_a_parody():
    from pochi.ai.writer import check_line
    assert check_line("ngl it's private or deleted fr, no cap 🥺", "pochi", "NOT_FOUND") == "too much slang"
    assert check_line("ngl it's private or deleted 🥺", "pochi", "NOT_FOUND") is None
