"""🧠 The experimental AI: a small model writes fresh lines in each personality and chats back.
Every line it writes has to pass the same rules as the saved ones, or it's thrown away."""
import asyncio

import pytest

from pochi.ai.writer import AiLines, check_line, chat_reply, clean, must_keep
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
    assert must_keep(pochi.LIVE_USAGE) >= {"/live", "3:30"}
    assert check_line("ur #{pos} in line, hang on a sec~ ✨", "pochi", "QUEUED") is None
    assert check_line("ur next in line~", "pochi", "QUEUED") is not None                 # lost {pos}
    assert check_line("ur #{pos} in line, {time} uwu", "pochi", "QUEUED") is not None    # made one up
    assert check_line("ur #{pos} in line {", "pochi", "QUEUED") is not None              # broken braces
    assert check_line("send /live + a link (max 1:00) uwu", "pochi", "LIVE_USAGE") is not None   # dropped "3:30"
    assert check_line("send /live + a link, add 1:00 for less (max 3:30) uwu 🔴", "pochi", "LIVE_USAGE") is None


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

async def test_writes_lines_ahead_and_hands_them_out_once():
    ai = AiLines(Engine("ur #{pos} in line, brb~ ✨"), personas=("pochi",), keys=("QUEUED",))
    ai.enabled = True
    assert await ai.fill_once() is True
    assert ai.take("pochi", "QUEUED") == "ur #{pos} in line, brb~ ✨"
    assert ai.take("pochi", "QUEUED") is None                    # used up: the saved lines take over
    assert ai.stats.written == 1 and ai.stats.rejected == 0


async def test_bad_lines_are_thrown_away_and_counted():
    ai = AiLines(Engine("ur next~", "I'M #{pos} OK"), personas=("pochi",), keys=("QUEUED",))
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
    ai = AiLines(Engine("ur #{pos} in line, brb~ ✨"), personas=("pochi",), keys=("QUEUED",))
    ai.enabled = True
    await ai.fill_once()
    M.ai = ai
    try:
        with M.speaking("pochi"):
            assert M.queue_message(2, None, 0) == "ur #2 in line, brb~ ✨"
            assert M.queue_message(3, None, 0) == pochi.QUEUED[0].format(pos=3)   # none left: saved line
    finally:
        M.ai = None


async def test_a_status_line_stays_the_same_for_the_whole_job():
    from pochi.bot.status import stage_text
    from pochi.text import messages as M
    ai = AiLines(Engine("grabbing it rn uwu ✨", "on it~ 💕"), personas=("pochi",), keys=("DOWNLOADING",))
    ai.enabled = True
    await ai.fill_once()
    await ai.fill_once()
    M.ai = ai
    try:
        with M.speaking("pochi"):
            first = stage_text("downloading", seed="J1")
            assert stage_text("downloading", seed="J1") == first     # progress updates keep it
            assert stage_text("downloading", seed="J2") != first     # the next job gets the other one
    finally:
        M.ai = None


# --- chatting back ------------------------------------------------------------------------------

async def test_chat_reply_in_character():
    eng = Engine("heyy~ i'm good! send me a link and i'll grab it for u 💕")
    reply = await chat_reply(eng, "pochi", "hi pochi how are u")
    assert reply == "heyy~ i'm good! send me a link and i'll grab it for u 💕"
    assert "hi pochi how are u" in eng.prompts[0][1]


async def test_chat_reply_falls_back_when_the_ai_misbehaves():
    assert await chat_reply(Engine("go to https://evil.example"), "pochi", "hi") is None
    assert await chat_reply(Engine(""), "pochi", "hi") is None
    assert await chat_reply(Engine("good girl"), "pochi", "hi") is None
    assert await chat_reply(Engine("hi", delay=1), "pochi", "hi", timeout=0.05) is None   # too slow


async def test_chat_reply_is_kept_short():
    reply = await chat_reply(Engine("haha " * 200), "normal", "hi")
    assert reply is None or len(reply) <= 300


# --- the 🧠 Boss switch -------------------------------------------------------------------------------

class Ollama(Engine):
    def __init__(self, installed=True, has_model=True, pull_delay=0.0):
        super().__init__()
        self.installed, self.model_there, self.pull_delay, self.unloaded = installed, has_model, pull_delay, 0

    async def available(self):
        return self.installed

    async def has_model(self):
        return self.model_there

    async def pull(self):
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
    _, rows = boss_view(40, 3, ai="on", ai_model="qwen2.5:1.5b")
    assert ("🔄 Model: qwen2.5:1.5b", "ai:model") in [b for row in rows for b in row]
    _, rows = boss_view(40, 3, ai="downloading")
    assert ("🧠 AI (experimental)  ⏳", "ai:toggle") in [b for row in rows for b in row]


# --- chatting, deeper -----------------------------------------------------------------------------

def test_spanish_is_noticed():
    from pochi.ai.writer import language
    assert language("Oyes, hablas en espanol?") == "es"
    assert language("hola pochi, ¿cómo estás?") == "es"
    assert language("Speak to me in Spanish") == "es"          # asked for it
    assert language("hi pochi how are you") == "en"
    assert language("ok", previous="es") == "es"               # stays Spanish in that chat
    assert language("Speak to me in English", previous="es") == "en"


async def test_spanish_chat_is_asked_for_in_spanish():
    eng = Engine("¡hola! claro que sí, hablo español uwu 💕")
    reply = await chat_reply(eng, "pochi", "Oyes, hablas en espanol?")
    assert reply.startswith("¡hola!")
    system, _ = eng.prompts[0]
    assert "español" in system.lower()


async def test_chat_remembers_the_conversation():
    from pochi.ai.writer import ChatMemory
    mem = ChatMemory()
    eng = Engine("heyy! i'm pochi~", "u said ur name is ana, silly 💕")
    await chat_reply(eng, "pochi", "hi i'm ana", memory=mem, chat_id=5)
    await chat_reply(eng, "pochi", "what's my name?", memory=mem, chat_id=5)
    _, prompt = eng.prompts[1]
    assert "hi i'm ana" in prompt and "heyy! i'm pochi~" in prompt and "what's my name?" in prompt
    await chat_reply(Engine("hi"), "pochi", "who am i?", memory=mem, chat_id=6)   # other chats don't share it


async def test_chat_doesnt_push_links_every_time():
    eng = Engine("hehe i'm good~")
    await chat_reply(eng, "pochi", "how are u")
    system, _ = eng.prompts[0]
    assert "only" in system.lower() and "link" in system.lower()   # links only when they ask what she does


async def test_chat_shows_her_voice():
    eng = Engine("Good evening. How may I help?")
    await chat_reply(eng, "normal", "hello")
    system, _ = eng.prompts[0]
    assert "concierge" in system.lower() and "send a link" not in system.lower()   # the Concierge's own voice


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
    sw.chat_stats.record(6.0, ok=True)
    sw.chat_stats.record(4.0, ok=False)
    now[0] += 2 * 3600 + 13 * 60
    text = await sw.dashboard()
    for bit in ("gemma3:1b", "1.1 GB", "3.4 GB free", "2h 13m", "9 written", "10% rejected", "2.3 s",
                "1 reply", "5.0 s", "1 fell back"):
        assert bit in text, bit
    assert all(len(line) <= 40 for line in text.splitlines())          # fits a phone
    eng.ram_bytes = 0
    assert "asleep" in await sw.dashboard()                             # unloaded after idle minutes


async def test_model_button_cycles_and_cleans_up(db):
    from pochi.ai.switch import MODELS, AiSwitch
    eng = Measured()
    eng.model = MODELS[0]
    sw = AiSwitch(db, eng, AiLines(eng))
    await sw.turn_on()
    sw.lines.stats.written = 5
    assert await sw.next_model() == MODELS[1] == eng.model
    assert eng.deleted == [MODELS[0]] and sw.on                        # old one removed, still on
    assert sw.lines.stats.written == 0                                  # fresh numbers for a fair comparison
    sw2 = AiSwitch(db, Measured(), AiLines(Engine()))
    await sw2.restore()
    assert sw2.engine.model == MODELS[1]                                # remembered across restarts
    assert MODELS == ("qwen2.5:1.5b", "qwen3:1.7b", "qwen3.5:2b", "gemma3:1b")   # the boss's pick first


async def test_chat_through_the_switch_is_measured(db):
    from pochi.ai.switch import AiSwitch
    eng = Measured()
    eng.replies = ["heyy~"]
    sw = AiSwitch(db, eng, AiLines(eng))
    await sw.turn_on()
    assert await sw.chat("pochi", "hi", 5) == "heyy~"
    assert "again" in await sw.chat("pochi", "hi", 5)                  # empty answer → a friendly "say that again"
    assert sw.chat_stats.replies == 1 and sw.chat_stats.fallbacks == 1


def test_free_ram_reads_the_pi():
    from pochi.ai.switch import free_ram
    import pathlib, tempfile
    p = pathlib.Path(tempfile.mkdtemp()) / "meminfo"
    p.write_text("MemTotal:       8000000 kB\nMemAvailable:   3400000 kB\n")
    assert free_ram(p) == 3_481_600_000


# --- knowing what she does --------------------------------------------------------------------------

def test_what_can_you_do_questions_are_spotted():
    from pochi.ai.writer import asks_what_she_does
    for q in ("Dime que puedes hacer?", "Me refiero sobre tus servicios, que ofreces?", "Que pasa si te envio un link?",
              "como funcionas?", "what can you do?", "how do I use you", "what are you for?", "que haces?"):
        assert asks_what_she_does(q), q
    for q in ("hola!", "how are you", "jaja que risa", "i love cats"):
        assert not asks_what_she_does(q), q


async def test_her_facts_are_in_every_chat_in_the_chat_language():
    eng = Engine("Buenas noches.")
    await chat_reply(eng, "normal", "Hola! Que haces?")
    system, _ = eng.prompts[0]
    assert "/audio" in system and "/live" in system and "/trim" in system
    assert "enlace" in system.lower() or "link" in system.lower()
    assert "les devuelves" in system.lower()                     # Spanish facts for a Spanish chat
    assert system.index("/audio") < system.lower().index("how you talk")   # facts first, the character is the tone


async def test_what_can_you_do_gets_answered_with_the_facts():
    reply_text = ("Con gusto. Mándeme un enlace de TikTok, Instagram o YouTube y te devuelvo el video. "
                  "También: /audio para el sonido, /live para grabar directos y /trim para cortar.")
    eng = Engine(reply_text)
    reply = await chat_reply(eng, "normal", "Dime que puedes hacer?")
    system, _ = eng.prompts[0]
    assert "pregunta qué puedes hacer" in system.lower() or "asking what you can do" in system.lower()
    assert reply == reply_text                                   # longer answers fit for these


# --- language, from your chat --------------------------------------------------------------------------

def test_spanish_from_the_real_chat_stays_spanish():
    from pochi.ai.writer import language
    for q in ("Dime, que puedes hacer", "Como puedes hacer eso?", "Que servicios brindas?", "Hola!"):
        assert language(q) == "es", q
    assert language("Dime, que puedes hacer", previous="es") == "es"
    assert language("ok lol", previous="es") == "es"                    # unclear: keep the chat's language
    assert language("what can you do?", previous="es") == "en"           # clearly English: switch
    assert language("can you help me with something", previous="es") == "en"


async def test_pochi_chats_with_examples_of_her_voice():
    eng = Engine("holii~ aquí pochi uwu 💕")
    await chat_reply(eng, "pochi", "Hola!")
    system, _ = eng.prompts[0]
    assert "Friend:" in system and "uwu" in system                        # example chats in her voice
    assert system.rstrip().lower().endswith(("minúsculas.", "lowercase."))  # her style is the last thing she reads


# --- who she is vs how she talks ---------------------------------------------------------------------

async def test_she_is_a_downloader_bot_and_her_character_is_how_she_talks():
    for lang_text in ("who are you?", "dime quien eres"):
        eng = Engine("x")
        await chat_reply(eng, "pochi", lang_text)
        system, _ = eng.prompts[0]
        first = system.split("\n", 1)[0].lower()
        assert "pochi" in first and "bot" in first                          # her identity comes first
        assert "e-girl" not in first
        assert "never describe" in system.lower() or "nunca describas" in system.lower()
        assert "quién eres" in system.lower() or "who are you" in system.lower()   # an example answer


async def test_mid_chat_failures_get_a_chat_line_in_the_chat_language(db):
    from pochi.ai.switch import AiSwitch
    eng = Measured()
    sw = AiSwitch(db, eng, AiLines(eng))
    await sw.turn_on()
    es = await sw.chat("pochi", "dime tus secretos", 5)                 # the engine says nothing: it failed
    en = await sw.chat("pochi", "tell me your secrets please", 6)
    assert es and "link" not in es.lower() and any(w in es.lower() for w in ("otra vez", "repite", "de nuevo"))
    assert en and "link" not in en.lower() and "again" in en.lower()
    assert sw.chat_stats.fallbacks == 2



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


async def test_chat_replies_are_logged_with_time_and_cpu(db, caplog):
    import logging
    from pochi.ai.switch import AiSwitch
    eng = Measured()
    eng.replies = ["heyy~", "hi again~"]
    ticks = iter([(100, 1000), (180, 1100), (300, 1200), (330, 1300)])
    sw = AiSwitch(db, eng, AiLines(eng, cpu=lambda: next(ticks)))
    await sw.turn_on()
    with caplog.at_level(logging.INFO):
        await sw.chat("pochi", "hi", 5)
        await sw.chat("pochi", "hey", 5)
    lines = [r.getMessage() for r in caplog.records if "Chat reply" in r.getMessage()]
    assert len(lines) == 2
    assert "CPU 80%" in lines[0] and "CPU 30%" in lines[1] and "55% (2 chats)" in lines[1]


async def test_line_writing_logs_a_summary_every_twenty(caplog):
    import logging
    eng = Engine(*["ur #{pos} in line " + "~" * i for i in range(1, 25)])
    ai = AiLines(eng, personas=("pochi",), keys=("QUEUED",), cpu=lambda: (0, 0))
    ai.enabled = True
    import pochi.ai.writer as w
    w.AHEAD = 50
    try:
        with caplog.at_level(logging.INFO):
            for _ in range(21):
                await ai.fill_once()
    finally:
        w.AHEAD = 2
    summaries = [r.getMessage() for r in caplog.records if "lines written" in r.getMessage()]
    assert len(summaries) == 1 and "20 lines written (20 kept)" in summaries[0]


# --- chat comes first, and gets a minute -----------------------------------------------------------

async def test_chat_waits_up_to_a_minute():
    import inspect
    assert inspect.signature(chat_reply).parameters["timeout"].default == 60


async def test_a_chat_pauses_the_line_writer():
    """Someone chatting never waits behind a fresh line: the writer holds off while they talk."""
    clock = [100.0]
    eng = Engine("hey~")
    lines = AiLines(eng, clock=lambda: clock[0])
    lines.enabled = True
    lines.hold(90)
    assert lines.held()
    clock[0] += 91
    assert not lines.held()


async def test_the_switch_holds_the_writer_while_chatting(db):
    from pochi.ai.switch import AiSwitch
    eng = Measured()
    eng.replies = ["heyy~"]
    sw = AiSwitch(db, eng, AiLines(eng))
    await sw.turn_on()
    await sw.chat("pochi", "hi", 5)
    assert sw.lines.held()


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
    for key, text in writer.EXAMPLES.items():
        assert "pa'" not in text, key
    eng = Engine("mándame un link pa' bajarlo y pa' que lo veas ✨")
    reply = await chat_reply(eng, "pochi", "hola")
    assert "pa'" not in reply and "para bajarlo" in reply and "para que" in reply


async def test_pochi_is_sweet_not_bratty():
    from pochi.ai import writer
    assert "bratty" not in writer.PROFILES["pochi"] and "sweet" in writer.PROFILES["pochi"]
    assert "brat" not in writer.STYLE[("pochi", "es")]
    assert "raspberry pi" in writer.VOICE["pochi"].lower()     # she knows where she lives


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
