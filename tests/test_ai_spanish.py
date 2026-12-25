"""🧠🇪🇸 Her AI writes in the boss's language: in Spanish, from her Spanish lines, with the same voice rules as
her saved ones and a Spanish spelling check (hunspell on the Pi; skipped if it isn't installed)."""
import pytest

from pochi.ai import writer as W
from pochi.ai.spelling import hunspell_speller
from pochi.ai.writer import AiLines, check_line
from pochi.text import messages as M

pytestmark = pytest.mark.anyio


class Engine:
    def __init__(self, *replies):
        self.replies, self.prompts = list(replies), []

    async def generate(self, prompt, system="", max_tokens=60, temperature=0.9, timeout=60):
        self.prompts.append((system, prompt))
        return self.replies.pop(0) if self.replies else ""


@pytest.fixture
def spanish(monkeypatch):
    monkeypatch.setattr(M, "language", "es")
    monkeypatch.setattr(W, "spell_es", lambda line: [])   # every word known, unless a test says otherwise
    monkeypatch.setattr(W, "WRITES_IN", ("en", "es"))     # the Spanish writer still works, for a better model someday


def test_a_good_spanish_line_passes(spanish):
    assert check_line("vas #{pos} en la fila, ya casi te toca 💕", "pochi", "QUEUED", "es") is None


@pytest.mark.parametrize("line, why", [
    ("you're #{pos} in line cutie 💕", "not spanish"),
    ("vas #{pos} en la fila, neta ya casi 💕", "regional slang"),
    ("vas #{pos} en la fila, hun 💕", "english pet name"),
    ("Vas #{pos} En La Fila 💕", "pochi writes in lowercase"),
    ("vas en la fila 💕", "placeholders"),
    ("vas #{pos} en la fila, estás listo? 💕", "gendered at the user"),
])
def test_spanish_lines_follow_her_spanish_rules(spanish, line, why):
    assert why in (check_line(line, "pochi", "QUEUED", "es") or "")


def test_misspelled_spanish_is_thrown_away(spanish, monkeypatch):
    monkeypatch.setattr(W, "spell_es", lambda line: ["filaa"])
    assert "misspelled" in check_line("vas #{pos} en la filaa 💕", "pochi", "QUEUED", "es")


def test_without_a_spanish_dictionary_spelling_is_skipped(spanish, monkeypatch):
    monkeypatch.setattr(W, "spell_es", None)
    assert check_line("vas #{pos} en la filaa 💕", "pochi", "QUEUED", "es") is None


async def test_in_spanish_she_writes_from_her_spanish_lines_and_hands_them_out(spanish):
    eng = Engine("vas #{pos} en la fila, ya casi te toca 💕")
    ai = AiLines(eng, keys=("QUEUED",), rng=lambda: 0.0)
    ai.enabled = True
    assert ai.due()
    assert await ai.fill_once()
    system, prompt = eng.prompts[0]
    assert "español" in system.lower() and "en la fila" in prompt
    assert ai.take("pochi", "QUEUED") == "vas #{pos} en la fila, ya casi te toca 💕"


async def test_switching_language_starts_a_fresh_batch(spanish, monkeypatch):
    ai = AiLines(Engine("vas #{pos} en la fila, ya casi te toca 💕"), keys=("QUEUED",), rng=lambda: 0.0,
                 today=lambda: "2026-12-22")
    ai.enabled = True
    await ai.fill_once()
    await ai.finish_day()
    assert not ai.due()
    monkeypatch.setattr(M, "language", "en")
    assert ai.take("pochi", "QUEUED") is None         # Spanish lines never reach an English chat
    assert ai.due()                                    # and English gets its own batch today


async def test_the_batch_remembers_its_language_across_a_restart(spanish):
    class Kv(dict):
        async def kv_get(self, k):
            return self.get(k)

        async def kv_set(self, k, v):
            self[k] = v

    kv = Kv()
    ai = AiLines(Engine("vas #{pos} en la fila, ya casi te toca 💕"), keys=("QUEUED",), store=kv,
                 today=lambda: "2026-12-22", rng=lambda: 0.0)
    ai.enabled = True
    await ai.fill_once()
    await ai.finish_day()
    again = AiLines(Engine(), keys=("QUEUED",), store=kv, today=lambda: "2026-12-22", rng=lambda: 0.0)
    again.enabled = True
    await again.load()
    assert again.take("pochi", "QUEUED") and not again.due()


def test_hunspell_lists_the_words_it_doesnt_know_and_skips_hers():
    calls = []

    def run(argv, text):
        calls.append((argv, text))
        return "filaa\nlindura\n"

    speller = hunspell_speller(run, dictionary="es_ES", known={"lindura"})
    assert speller("vas #{pos} en la filaa, lindura /live 💕") == ["filaa"]
    assert calls[0][0][:3] == ["hunspell", "-d", "es_ES"] and "{pos}" not in calls[0][1] and "/live" not in calls[0][1]


def test_no_hunspell_or_no_spanish_dictionary_means_no_speller(tmp_path):
    from pochi.ai.spelling import find_spanish
    assert find_spanish(tmp_path, which=lambda name: "/usr/bin/hunspell") is None
    (tmp_path / "es_CR.dic").write_text("1\nhola\n")
    assert find_spanish(tmp_path, which=lambda name: None) is None
    assert find_spanish(tmp_path, which=lambda name: "/usr/bin/hunspell") == "es_CR"


def test_her_lines_are_made_lowercase_instead_of_thrown_away():
    """🔡 The model forgets she writes in lowercase: fixed, not thrown away. Placeholders, commands, sizes and
    site names stay exactly as written."""
    from pochi.ai.writer import lowercase
    assert lowercase("🤗 Cualquier cosa por ti, Corazón! 🔥") == "🤗 cualquier cosa por ti, corazón! 🔥"
    assert lowercase("Vas #{pos} En La Fila, Mira /Live") == "vas #{pos} en la fila, mira /Live"
    assert lowercase("Your TikTok is 50 MB, {Name}") == "your tiktok is 50 MB, {Name}"     # her english style
    assert lowercase("Tu TikTok Pesa 50 MB", "es") == "tu TikTok pesa 50 MB"               # her spanish style
    assert lowercase("ÁNIMO, YA CASI") == "ánimo, ya casi"


async def test_the_writer_lowercases_before_checking(spanish):
    eng = Engine("Vas #{pos} En La Fila, Ya Casi Te Toca 💕")
    ai = AiLines(eng, keys=("QUEUED",), rng=lambda: 0.0)
    ai.enabled = True
    await ai.fill_once()
    assert ai.take("pochi", "QUEUED") == "vas #{pos} en la fila, ya casi te toca 💕"


async def test_the_bakeoff_lowercases_too(spanish):
    from pochi.ai import bakeoff

    class E(Engine):
        async def has_model(self):
            return True

        async def unload(self):
            pass

    [r] = await bakeoff.run(["m"], lambda m: E("Vas #{pos} En La Fila, Ya Casi Te Toca 💕"),
                            keys=("QUEUED",), langs=("es",))
    assert r.lines[0].text == "vas #{pos} en la fila, ya casi te toca 💕" and r.lines[0].why is None


def test_spanish_chat_sounds_arent_spelling_mistakes():
    from pochi.ai.spelling import hunspell_speller
    speller = hunspell_speller(lambda argv, text: "ayy\njaja\njejeje\nfilaa\n", dictionary="es_ES")
    assert speller("ayy jaja jejeje, la filaa") == ["filaa"]


def test_her_pet_names_and_their_cute_forms_are_spelled_right():
    """'lindurita' was flagged as a typo."""
    from pochi.ai import spelling
    words = spelling._her_words()
    assert {"lindura", "lindurita", "tesorito", "cielito", "corazoncito"} <= set(words)


async def test_her_daily_ai_lines_are_off_in_spanish(monkeypatch):
    """The boss tried every model that fits the Pi: none writes Spanish well enough. Saved lines only."""
    from pochi.ai.writer import AiLines
    from pochi.text import messages as M
    monkeypatch.setattr(M, "language", "es")
    ai = AiLines(None, personas=("pochi",), keys=("QUEUED",), rng=lambda: 0.0)
    ai.enabled = True
    ai.ready[("pochi", "QUEUED")].append("vas #{pos} en la fila 🥺")
    ai.lang = "es"
    assert not ai.due()                                   # nothing to write: the model never loads
    assert ai.take("pochi", "QUEUED") is None            # and nothing handed out
    monkeypatch.setattr(M, "language", "en")
    assert ai.due()
