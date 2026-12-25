"""🌐 One language for everyone, chosen by the boss (English until switched)."""
import pytest

from pochi.ai.writer import AiLines
from pochi.storage.db import Database
from pochi.text import messages as M

pytestmark = pytest.mark.anyio


@pytest.fixture
async def db(tmp_path):
    d = await Database.open(tmp_path / "l.db")
    yield d
    await d.close()


@pytest.fixture(autouse=True)
def english_after(monkeypatch):
    monkeypatch.setattr(M, "language", "en")


async def test_language_is_english_until_the_boss_switches_and_it_survives_a_restart(db):
    await M.load_language(db)
    assert M.language == "en"
    await M.set_language(db, "es")
    assert M.language == "es"
    M.language = "en"
    await M.load_language(db)
    assert M.language == "es"


async def test_an_unknown_language_is_refused(db):
    with pytest.raises(ValueError):
        await M.set_language(db, "fr")


def test_a_name_missing_in_spanish_falls_back_to_english(monkeypatch):
    from pochi.text import normal_es, pochi_es
    monkeypatch.setattr(M, "language", "es")
    assert M.STATUS_TITLE == "📋 qué está pasando"                 # written in Spanish: Spanish
    monkeypatch.delattr(pochi_es, "STATUS_TITLE")
    monkeypatch.delattr(normal_es, "STATUS_TITLE")
    assert M.STATUS_TITLE == "📋 what's going on rn"               # a line not written yet: never an error
    with M.speaking("normal"):
        assert M.STATUS_TITLE == "📋 Status"                       # the Concierge's English, not Pochi's


def test_ai_lines_never_reach_a_spanish_chat(monkeypatch):
    lines = AiLines(engine=None, rng=lambda: 0.0)
    lines.enabled = True
    lines.ready[("pochi", "THANKED")].append("anytime bestie 🫶")
    assert lines.take("pochi", "THANKED") == "anytime bestie 🫶"
    monkeypatch.setattr(M, "language", "es")
    assert lines.take("pochi", "THANKED") is None


def test_the_boss_page_shows_the_language_switch():
    from pochi.bot.prefs import boss_view
    _, rows = boss_view(40, 3, language="es")
    assert [("🌐 Language  🇪🇸 Español", "lang:toggle")] in rows
    _, rows = boss_view(40, 3)
    assert [("🌐 Language  🇺🇸 English", "lang:toggle")] in rows


def test_help_follows_the_language(monkeypatch):
    from pochi.text import pochi_es
    monkeypatch.setattr(M, "language", "es")
    monkeypatch.setattr(pochi_es, "HELP_PAGES", {"home": "ayuda 💕"}, raising=False)
    text, _ = M.help_view(is_admin=False)
    assert text == "ayuda 💕"


def test_the_ai_writes_in_spanish_too_once_english_is_done(monkeypatch):
    """🧠🇪🇸 Her AI now writes in the boss's language: an English batch done today doesn't cover Spanish."""
    lines = AiLines(engine=None, today=lambda: "2026-12-21")
    lines.done_day, lines.done_lang = "2026-12-21", "en"
    assert lines.due() is False
    monkeypatch.setattr(M, "language", "es")
    monkeypatch.setattr("pochi.ai.writer.WRITES_IN", ("en", "es"))   # if Spanish is ever turned back on
    assert lines.due() is True


def test_the_language_is_loaded_before_anything_is_sent_after_a_restart():
    """🔄 Restart notices (RESUMED, INTERRUPTED) go out right after the queue recovers: in the boss's language."""
    from pathlib import Path
    src = Path("pochi/app.py").read_text()
    assert src.index("await M.load_language(db)") < src.index("await queue.recover()")
