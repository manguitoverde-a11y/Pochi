"""🧠 The experimental AI: a small model writes fresh lines in each personality and chats back.
Every line it writes has to pass the same rules as the saved ones, or it's thrown away."""
import asyncio

import pytest

from vid_down.ai.writer import AiLines, check_line, chat_reply, clean, must_keep
from vid_down.text import pochi, robot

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
    assert check_line("QUEUE_SLOT: #{pos}. Awaiting cycles.", "robot", "QUEUED") is None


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
    eng = Engine("QUEUE_SLOT: #{pos}. Awaiting cycles.")
    ai = AiLines(eng, personas=("robot",), keys=("QUEUED",))
    ai.enabled = True
    await ai.fill_once()
    system, prompt = eng.prompts[0]
    assert "robot" in system.lower() and "{pos}" in prompt
    assert any(line in prompt for line in robot.QUEUED)


async def test_messages_use_an_ai_line_when_there_is_one():
    from vid_down.text import messages as M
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
    from vid_down.bot.status import stage_text
    from vid_down.text import messages as M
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
    from vid_down.storage.db import Database
    d = await Database.open(tmp_path / "ai.db")
    yield d
    await d.close()


async def test_switching_on_and_off(db):
    from vid_down.ai.switch import AiSwitch
    from vid_down.text import messages as M
    eng = Ollama()
    sw = AiSwitch(db, eng, AiLines(eng))
    assert await sw.turn_on() == "on" and sw.on and M.ai is sw.lines and sw.lines.enabled
    assert await AiSwitch(db, eng, AiLines(eng)).wanted()            # remembered across restarts
    await sw.turn_off()
    assert not sw.on and M.ai is None and eng.unloaded == 1          # RAM freed right away
    assert not await sw.wanted()


async def test_first_time_downloads_the_model_then_says_so(db):
    from vid_down.ai.switch import AiSwitch
    from vid_down.text import messages as M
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
    from vid_down.ai.switch import AiSwitch
    sw = AiSwitch(db, Ollama(installed=False), AiLines(Engine()))
    assert await sw.turn_on() == "missing" and not sw.on and not await sw.wanted()
    assert "install" in sw.summary().lower()


async def test_boss_page_shows_the_ai_row():
    from vid_down.bot.prefs import boss_view
    text, rows = boss_view(40, 3, ai="on", ai_summary="12 written · 8% rejected")
    assert ("🧠 AI (experimental)  🟢", "ai:toggle") in [b for row in rows for b in row]
    assert "12 written" in text
    _, rows = boss_view(40, 3, ai="downloading")
    assert ("🧠 AI (experimental)  ⏳", "ai:toggle") in [b for row in rows for b in row]


# --- chatting, deeper -----------------------------------------------------------------------------

def test_spanish_is_noticed():
    from vid_down.ai.writer import language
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
    from vid_down.ai.writer import ChatMemory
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
    eng = Engine("Greetings, Earthling.")
    await chat_reply(eng, "alien", "hello")
    system, _ = eng.prompts[0]
    from vid_down.text import alien
    assert alien.SENDING[0] in system and "send a link" not in system.lower()   # her own lines show her voice
