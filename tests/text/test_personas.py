"""Two personalities: Pochi (anime girl, default) and Normal. Each person picks one in /settings."""
import string

import pytest

from vid_down.bot.prefs import Prefs, settings_view
from vid_down.bot.status import stage_text
from vid_down.core.errors import TooLarge, Unsupported
from vid_down.storage.db import Database
from vid_down.text import messages as M
from vid_down.text import normal, pochi


def _texts(mod):
    return {k: v for k, v in vars(mod).items() if k.isupper() and isinstance(v, str)}


def _fields(s):
    return {f for _, f, _, _ in string.Formatter().parse(s) if f}


def test_both_personas_have_every_message_with_the_same_placeholders():
    p, n = _texts(pochi), _texts(normal)
    assert set(p) == set(n)
    for k in p:
        assert _fields(p[k]) == _fields(n[k]), k


def test_pochi_is_the_default():
    assert M.persona_var.get() == "pochi"
    assert M.NOT_FOUND == pochi.NOT_FOUND
    assert "pochi" in M.START


def test_messages_follow_the_active_persona():
    with M.speaking("normal"):
        assert M.NOT_FOUND == normal.NOT_FOUND
        assert Unsupported().user_message == normal.UNSUPPORTED
        assert TooLarge(1).user_message == normal.TOO_BIG.format(limit=50)
        assert stage_text("downloading") == normal.DOWNLOADING
        assert M.queue_message(3, None, 0) == normal.QUEUED.format(pos=3)
    assert M.NOT_FOUND == pochi.NOT_FOUND


def test_unknown_persona_falls_back_to_pochi():
    with M.speaking("pirate"):
        assert M.NOT_FOUND == pochi.NOT_FOUND


def test_normal_is_plain():
    for k, v in _texts(normal).items():
        for word in ("Senpai", "uwu", "baka", "nya", "desu", "Onii-chan", "~"):
            assert word.lower() not in v.lower(), (k, word)


@pytest.fixture
async def db(tmp_path):
    d = await Database.open(tmp_path / "p.db")
    yield d
    await d.close()


@pytest.mark.anyio
async def test_persona_pref_defaults_cycles_and_persists(db):
    p = Prefs(db)
    assert await p.persona(5) == "pochi"
    assert await p.next_persona(5) == "normal"
    assert await Prefs(db).persona(5) == "normal"
    assert await p.persona(6) == "pochi"
    assert await p.next_persona(5) == "pochi"


def test_settings_view_has_a_personality_button():
    with M.speaking("normal"):
        _, rows = settings_view({"tiktok_music": False, "delete_link": True, "spoiler": True}, persona="normal")
    assert rows[-1] == [(M.PERSONA_BUTTON.format(name=M.PERSONA_NAMES["normal"]), "persona:next")]


@pytest.mark.parametrize("persona", ["pochi", "normal"])
def test_start_is_short_and_points_to_help(persona):
    with M.speaking(persona):
        assert "/help" in M.START and "/trim" not in M.START and len(M.START) < 200


@pytest.mark.parametrize("persona", ["pochi", "normal"])
def test_boss_commands_only_in_the_boss_help(persona):
    boss = ("/update", "/cookies", "/adduser", "/removeuser", "/channel", "/users")
    with M.speaking(persona):
        friend, admin = M.help_text(is_admin=False), M.help_text(is_admin=True)
    assert not any(c in friend for c in boss)
    assert all(c in admin for c in boss) and admin.startswith(friend)
    for c in ("/trim", "/convert", "/settings", "/info", "/status"):
        assert c in friend


@pytest.mark.parametrize("persona", ["pochi", "normal"])
def test_queue_message_short_and_long_instagram_waits(persona):
    import time as _t
    now = _t.mktime((2026, 12, 10, 13, 0, 0, 0, 0, -1))
    with M.speaking(persona):
        assert M.queue_message(3, None, now) == M.QUEUED.format(pos=3)
        assert M.queue_message(2, 600, now) == M.QUEUED_IG_AT.format(pos=2, time="13:10")   # always a clock time
        assert M.queue_message(2, 90 * 60, now) == M.QUEUED_IG_AT.format(pos=2, time="14:30")


def test_resumed_message_in_both_personalities():
    for persona in ("pochi", "normal"):
        with M.speaking(persona):
            assert M.RESUMED and "{" not in M.RESUMED
