"""🧪 The model bake-off: several models stay on the Pi, /aitest has each one write the same messages in English
and Spanish, and the boss sees what passed, what the checks threw away (and why) and how fast each was.
⭐ under a line keeps it in her saved lines for good."""
import json

import pytest

from pochi.ai import bakeoff as B
from pochi.ai import writer as W
from pochi.ai.switch import DEFAULT_MODEL, AiSwitch, NotEnoughSpace, models_view
from pochi.ai.writer import AiLines
from pochi.text import messages as M

pytestmark = pytest.mark.anyio
GB = 1_000_000_000


@pytest.fixture
async def db(tmp_path):
    from pochi.storage.db import Database
    d = await Database.open(tmp_path / "b.db")
    yield d
    await d.close()


@pytest.fixture(autouse=True)
def no_hunspell(monkeypatch):
    monkeypatch.setattr(W, "spell_es", None)
    yield
    M.keepers.clear()


class Engine:
    """A stand-in Ollama: knows which models are on the Pi and answers with scripted lines."""

    def __init__(self, model=DEFAULT_MODEL, on_pi=None, replies=None, url="http://x"):
        self.model, self.url = model, url
        self.on_pi = on_pi if on_pi is not None else {DEFAULT_MODEL: 2 * GB}
        self.replies, self.deleted, self.unloaded, self.pulled = list(replies or []), [], 0, []

    async def available(self):
        return True

    async def has_model(self):
        return self.model in self.on_pi

    async def models(self):
        return dict(self.on_pi)

    async def pull(self, on_progress=None):
        self.on_pi[self.model] = 2 * GB
        self.pulled.append(self.model)

    async def delete(self, name):
        self.deleted.append(name)
        self.on_pi.pop(name, None)

    async def unload(self):
        self.unloaded += 1

    async def generate(self, prompt, system="", max_tokens=60, temperature=0.9, timeout=60):
        return self.replies.pop(0) if self.replies else ""


def switch(db, eng, free=50 * GB):
    return AiSwitch(db, eng, AiLines(eng), free_disk=lambda: free)


# --- keeping several models -------------------------------------------------------------------------------

async def test_trying_a_model_keeps_the_old_one(db):
    eng = Engine(on_pi={DEFAULT_MODEL: 2 * GB, "gemma3:1b": GB})
    sw = switch(db, eng)
    await sw.set_model("gemma3:1b")
    assert eng.deleted == [] and await sw.kept() == [DEFAULT_MODEL, "gemma3:1b"]


async def test_no_room_no_download(db):
    sw = switch(db, Engine(), free=3 * GB)
    with pytest.raises(NotEnoughSpace):
        await sw.add_model("big:7b")
    assert sw.engine.model == DEFAULT_MODEL


async def test_a_model_already_on_the_pi_needs_no_room(db):
    eng = Engine(on_pi={DEFAULT_MODEL: 2 * GB, "gemma3:1b": GB})
    sw = switch(db, eng, free=1 * GB)
    assert await sw.set_model("gemma3:1b") == "gemma3:1b"


async def test_removing_a_model_frees_its_space_but_never_the_one_in_use(db):
    eng = Engine(on_pi={DEFAULT_MODEL: 2 * GB, "gemma3:1b": GB})
    sw = switch(db, eng)
    await sw.set_model("gemma3:1b")
    assert await sw.remove_model("gemma3:1b") is False                  # in use
    assert await sw.remove_model(DEFAULT_MODEL) is True
    assert eng.deleted == [DEFAULT_MODEL] and await sw.kept() == ["gemma3:1b"]


async def test_the_models_screen_shows_each_one_its_size_and_buttons(db):
    eng = Engine(on_pi={DEFAULT_MODEL: 2 * GB, "gemma3:1b": GB})
    sw = switch(db, eng)
    await sw.set_model("gemma3:1b")
    text, rows = await models_view(sw)
    assert "✅ gemma3:1b · 1.0 GB" in text and "Fiendish_LLAMA_3B · 2.0 GB" in text and "/aitest" in text
    assert rows == [[("✅ Use Fiendish_LLAMA_3B", "aim:use:0"), ("🗑", "aim:del:0")]]


# --- the bake-off ---------------------------------------------------------------------------------------------

GOOD = {("en", "THANKED"): "aww stop it, ur making me blush 🥹",
        ("es", "THANKED"): "ay basta, me vas a hacer sonrojar 🥹"}


async def test_each_model_writes_the_same_messages_in_both_languages_and_is_timed():
    engines = {}

    def make(model):
        engines[model] = Engine(model, on_pi={"a": GB, "b": GB},
                                replies=[GOOD[("en", "THANKED")], "de nada, Hun 😳"])
        return engines[model]

    t = iter(range(100))
    results = await B.run(["a", "b", "gone"], make, keys=("THANKED",), langs=("en", "es"), clock=lambda: next(t))
    a, _, gone = results
    assert a.model == "a" and len(a.lines) == 2 and a.seconds > 0
    assert [l.why is None for l in a.lines] == [True, False]
    assert (a.lines[0].lang, a.lines[1].lang) == ("en", "es") and a.lines[1].why
    assert gone.error == "not on the Pi" and not gone.lines
    assert engines["a"].unloaded == 1                                  # its RAM back before the next one


async def test_the_report_shows_kept_and_thrown_away_lines_with_stars_for_the_usable_ones():
    r = B.Result("hf.co/x/Cute_3B-GGUF:Q4_K_M", seconds=6.25, lines=[
        B.Tried("en", "THANKED", "aww stop it 🥹", None),
        B.Tried("es", "THANKED", "de nada, hun", "english pet name"),
        B.Tried("en", "QUEUED", "ur in line", "placeholders []")])        # can't be used: missing #{pos}
    text, rows = B.report(r, index=0)
    assert "Cute_3B" in text and "1/3 kept" in text and "6.2 s each" in text
    assert "1. 🇺🇸 ✅ aww stop it 🥹" in text and "2. 🇪🇸 ❌ de nada, hun\n     english pet name" in text
    assert rows == [[("⭐ 1", "ait:0:0"), ("⭐ 2", "ait:0:1")]]          # 3 is broken: no star


# --- ⭐ keepers ---------------------------------------------------------------------------------------------------

async def test_a_starred_line_joins_her_saved_lines_in_its_language(db, monkeypatch):
    await B.save_results(db, [B.Result("a", 1.0, [B.Tried("es", "THANKED", "ay, me sonrojas 🥹", None)])])
    assert await B.star(db, 0, 0) is True
    monkeypatch.setattr(M, "language", "es")
    assert "ay, me sonrojas 🥹" in M.pool("THANKED")
    monkeypatch.setattr(M, "language", "en")
    assert "ay, me sonrojas 🥹" not in M.pool("THANKED")
    assert await B.star(db, 0, 0) is False                               # tapped again: taken back out
    monkeypatch.setattr(M, "language", "es")
    assert "ay, me sonrojas 🥹" not in M.pool("THANKED")


async def test_keepers_come_back_after_a_restart(db, monkeypatch):
    await B.save_results(db, [B.Result("a", 1.0, [B.Tried("en", "THANKED", "omg stop 🥹", None)])])
    await B.star(db, 0, 0)
    M.keepers.clear()
    await B.load_keepers(db)
    assert "omg stop 🥹" in M.pool("THANKED")
    assert json.loads(await db.kv_get(B.KEEPERS_KV))


async def test_a_line_that_breaks_placeholders_can_never_be_starred(db):
    await B.save_results(db, [B.Result("a", 1.0, [B.Tried("en", "QUEUED", "ur in line", "placeholders []")])])
    assert await B.star(db, 0, 0) is None


# --- gaps found in the first real bake-off -----------------------------------------------------------------

def test_a_line_of_only_emoji_or_kaomoji_is_thrown_away():
    from pochi.ai.writer import check_line
    assert "no words" in check_line("(｡•ᴗ-)✧", "pochi", "THANKED", "en")
    assert "no words" in check_line("(˘ᴗ˘)✨ 💖", "pochi", "THANKED", "es")


def test_invisible_characters_are_cleaned_out():
    from pochi.ai.writer import clean
    assert clean("(˘\u200c\u200c\u200cᴗ˘\u200c)✨ hola\u200b") == "(˘ᴗ˘)✨ hola"
    assert clean("👩\u200d💻 listo") == "👩\u200d💻 listo"                   # emoji joiners stay


def test_ollamas_reason_shows_in_the_report():
    import io
    import urllib.error
    err = urllib.error.HTTPError("http://x/api/generate", 500, "Internal Server Error", {},
                                 io.BytesIO(b'{"error":"model requires more system memory (5.2 GiB)"}'))
    assert B.why_stopped(err) == "Ollama said: model requires more system memory (5.2 GiB)"
    assert B.why_stopped(TimeoutError()) == "stopped (TimeoutError)"


# --- 🏆 remembering every model tested, even deleted ones ------------------------------------------------------

def res(model, kept, total, seconds):
    return B.Result(model, seconds, [B.Tried("en", "THANKED", f"line {i}", None if i < kept else "too long")
                                     for i in range(total)])


async def test_scores_are_remembered_and_added_up_across_rounds(db):
    await B.record(db, [res("fiendish", 1, 8, 30.0)], day="2026-12-22")
    await B.record(db, [res("fiendish", 3, 8, 20.0), res("qwen", 6, 8, 34.0)], day="2026-12-23")
    h = await B.history(db)
    assert h["fiendish"] == {"kept": 4, "total": 16, "seconds": 25.0, "runs": 2, "day": "2026-12-23"}
    assert h["qwen"]["kept"] == 6


async def test_a_model_that_stopped_isnt_scored(db):
    await B.record(db, [B.Result("broken", error="Ollama said: no memory")], day="2026-12-22")
    assert await B.history(db) == {}


def test_the_scoreboard_ranks_everyone_ever_tested_and_says_which_are_still_on_the_pi():
    h = {"hf.co/x/Fiendish_LLAMA_3B_GGUF:Q4_K_M": {"kept": 4, "total": 16, "seconds": 25.0, "runs": 2, "day": "d"},
         "qwen": {"kept": 6, "total": 8, "seconds": 34.0, "runs": 1, "day": "d"}}
    text = B.scoreboard(h, on_pi={"qwen"}, active="qwen")
    assert text.index("qwen") < text.index("Fiendish_LLAMA_3B")                 # best first
    assert "1. ✅ qwen · 75% kept · 34 s" in text and "2. 🗑 Fiendish_LLAMA_3B · 25% kept · 25 s" in text


def test_the_picker_ticks_models_never_tested():
    text, rows = B.picker(["fiendish", "qwen", "gemma3:4b"], {"fiendish": {"kept": 1, "total": 8, "seconds": 30,
                                                                       "runs": 1, "day": "d"}}, chosen=None)
    assert rows[0] == [("☐ fiendish · 12%", "aip:t:0")]
    assert rows[1] == [("☑ qwen · new", "aip:t:1")] and rows[2] == [("☑ gemma3:4b · new", "aip:t:2")]
    assert rows[-1] == [("▶️ Test 2", "aip:go"), ("🏆 Scores", "aip:board")]


def test_when_every_model_was_tested_all_are_ticked():
    h = {"a": {"kept": 1, "total": 8, "seconds": 3, "runs": 1, "day": "d"}}
    _, rows = B.picker(["a"], h, chosen=None)
    assert rows[0] == [("☑ a · 12%", "aip:t:0")]


async def test_ticking_is_remembered_while_choosing(db):
    models = ["a", "b"]
    assert await B.toggle(db, models, {}, 0) == {"b"}             # both new so both ticked, then a untick
    assert await B.chosen(db, models, {}) == {"b"}


def test_a_placeholders_name_left_in_the_text_is_thrown_away():
    """'pos. va #{pos}': the model copied the placeholder's name into the line."""
    from pochi.ai.writer import check_line
    assert "leftover" in check_line("pos. va #{pos}, ya te atiendo 💖", "pochi", "QUEUED", "es")
    assert check_line("vas #{pos} en la fila, ya casi te toca 💕", "pochi", "QUEUED", "es") is None


def test_curly_apostrophes_are_straightened_so_spelling_isnt_fooled():
    """'don’t' was flagged as misspelled ['t']."""
    from pochi.ai.writer import check_line, clean
    assert clean("don’t worry, i‘m here") == "don't worry, i'm here"
    assert check_line(clean("#{pos} in line? don’t worry, i’m here cutie 💕"), "pochi", "QUEUED", "en") is None


def test_her_apostrophe_style_isnt_a_spelling_mistake():
    """comin', nothin', 'cause, lil', y'all: dropped letters are her style."""
    from pochi.ai.words import unknown
    assert unknown("i'm comin' soon, nothin' to worry 'bout, lil' cutie, y'all wait 'cause it's cute") == []
    assert unknown("i'm comn' soon") == ["comn"]                          # a real typo still counts


# --- 🌐 only the boss's language: English is the easy part, Spanish is what matters ------------------------

async def test_the_test_writes_only_in_the_bosss_language_8_different_messages(monkeypatch):
    monkeypatch.setattr(M, "language", "es")

    class E:
        async def has_model(self):
            return True

        async def generate(self, *a, **k):
            return "vas #{pos} en la fila, ya casi te toca 💕"

        async def unload(self):
            pass

    [r] = await B.run(["m"], lambda m: E())
    assert len(r.lines) == 8 and {t.lang for t in r.lines} == {"es"}
    assert len({t.key for t in r.lines}) == 8


async def test_each_language_has_its_own_scoreboard(db, monkeypatch):
    monkeypatch.setattr(M, "language", "es")
    await B.record(db, [res("qwen", 6, 8, 30.0)], day="2026-12-23")
    assert (await B.history(db))["qwen"]["kept"] == 6
    monkeypatch.setattr(M, "language", "en")
    assert await B.history(db) == {}
    assert "Spanish" in B.scoreboard({"qwen": {"kept": 6, "total": 8, "seconds": 3, "runs": 1, "day": "d"}},
                                     on_pi=set(), lang="es")


def test_the_picker_says_which_language_it_tests(monkeypatch):
    monkeypatch.setattr(M, "language", "es")
    text, _ = B.picker(["a"], {}, None)
    assert "8 lines each, in Spanish" in text


async def test_the_test_reports_its_progress_line_by_line(monkeypatch):
    monkeypatch.setattr(M, "language", "es")
    seen = []

    class E:
        async def has_model(self):
            return True

        async def generate(self, *a, **k):
            return "vas #{pos} en la fila, ya casi te toca 💕"

        async def unload(self):
            pass

    async def progress(done, total):
        seen.append((done, total))

    await B.run(["a", "b"], lambda m: E(), keys=("QUEUED", "THANKED"), on_progress=progress)
    assert seen[-1] == (4, 4) and seen[0] == (1, 4)


def test_time_left_is_worked_out_from_the_lines_so_far():
    assert B.progress_text("write", 5, 24, elapsed=100) == \
        "🧪 Writing: 5 of 24 lines\n⏱️ about 7 min left, then ⚖️ the judge"
    assert B.progress_text("judge", 9, 18, elapsed=45) == "⚖️ Judging: 9 of 18 lines\n⏱️ about 1 min left"
    assert B.progress_text("write", 0, 24, elapsed=0) == "🧪 Writing: 0 of 24 lines\n⏱️ working out the time…"


def test_the_scoreboard_note_says_the_judge_is_optional():
    from pochi.ai import bakeoff
    text = bakeoff.scoreboard({}, set(), None, "es") if False else bakeoff.scoreboard(
        {"m": {"kept": 1, "total": 2, "seconds": 3, "runs": 1}}, {"m"}, None, "es")
    assert "if one is on" in text


def test_the_boss_picks_the_test_language_in_the_picker(monkeypatch):
    monkeypatch.setattr(M, "language", "es")                        # Pochi speaks Spanish...
    text, rows = B.picker(["a"], {}, None, lang="en")                # ...but the boss tests in English
    assert "8 lines each, in English" in text
    assert rows[-2] == [("🇺🇸 English ✓", "aip:l:en"), ("🇪🇸 Spanish", "aip:l:es")]


async def test_the_test_language_is_remembered_and_starts_as_hers(db, monkeypatch):
    monkeypatch.setattr(M, "language", "es")
    assert await B.test_lang(db) == "es"
    await B.set_test_lang(db, "en")
    assert await B.test_lang(db) == "en"
    await B.set_test_lang(db, "xx")                                  # not a language she speaks: ignored
    assert await B.test_lang(db) == "en"
