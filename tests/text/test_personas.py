"""Four personalities: Pochi (anime girl, default), Normal, Pochi-Bot (robot) and Alien Pochi. Each person picks one in /settings."""
import string

import pytest

from pochi.bot.prefs import Prefs, settings_view
from pochi.bot.status import stage_text
from pochi.core.errors import TooLarge, Unsupported
from pochi.storage.db import Database
from pochi.text import messages as M
from pochi.text import alien, normal, pochi, robot


def _texts(mod):
    return {k: v for k, v in vars(mod).items() if k.isupper() and isinstance(v, (str, tuple))}


def _fields(s):
    return {f for _, f, _, _ in string.Formatter().parse(s) if f}


def test_both_personas_have_every_message_with_the_same_placeholders():
    p, n = _texts(pochi), _texts(normal)
    assert set(p) == set(n)
    for k in p:
        pool = p[k] if isinstance(p[k], tuple) else (p[k],)       # Pochi can have several lines for one step
        for line in pool:
            assert _fields(line) == _fields(n[k] if isinstance(n[k], str) else n[k][0]), k


def test_pochi_is_the_default():
    assert M.persona_var.get() == "pochi"
    assert M.NOT_FOUND == pochi.NOT_FOUND[0]
    assert "pochi" in M.START


def test_messages_follow_the_active_persona():
    with M.speaking("normal"):
        assert M.NOT_FOUND == normal.NOT_FOUND
        assert Unsupported().user_message == normal.UNSUPPORTED
        assert TooLarge(1).user_message == normal.TOO_BIG.format(limit=50)
        assert stage_text("downloading") == normal.DOWNLOADING
        assert M.queue_message(3, None, 0) == normal.QUEUED.format(pos=3)
    assert M.NOT_FOUND == pochi.NOT_FOUND[0]


def test_unknown_persona_falls_back_to_pochi():
    with M.speaking("pirate"):
        assert M.NOT_FOUND == pochi.NOT_FOUND[0]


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
    assert await p.next_persona(5) == "robot"
    assert await p.next_persona(5) == "alien"
    assert await p.next_persona(5) == "pochi"


def test_settings_view_has_a_personality_button():
    with M.speaking("normal"):
        _, rows = settings_view({"tiktok_music": False, "delete_link": True, "spoiler": True}, persona="normal")
    assert rows[-1] == [("🎭 Talks like: Normal 💬", "persona:next")]


@pytest.mark.parametrize("persona", ["pochi", "normal", "robot", "alien"])
def test_start_is_short_and_points_to_help(persona):
    with M.speaking(persona):
        assert "/help" in M.START and "/trim" not in M.START and len(M.START) < 200


@pytest.mark.parametrize("persona", ["pochi", "normal", "robot", "alien"])
def test_boss_commands_only_in_the_boss_help(persona):
    boss = ("/update", "/cookies", "/adduser", "/removeuser", "/channel", "/users")
    with M.speaking(persona):
        friend, admin = M.help_text(is_admin=False), M.help_text(is_admin=True)
    assert not any(c in friend for c in boss)
    assert all(c in admin for c in boss) and admin.startswith(friend)
    for c in ("/trim", "/convert", "/settings", "/info", "/status"):
        assert c in friend


@pytest.mark.parametrize("persona", ["pochi", "normal", "robot", "alien"])
def test_queue_message_short_and_long_instagram_waits(persona):
    import time as _t
    now = _t.mktime((2026, 12, 10, 13, 0, 0, 0, 0, -1))
    with M.speaking(persona):
        assert M.queue_message(3, None, now) == M.QUEUED.format(pos=3)
        assert M.queue_message(2, 600, now) == M.QUEUED_IG_AT.format(pos=2, time="13:10")   # always a clock time
        assert M.queue_message(2, 90 * 60, now) == M.QUEUED_IG_AT.format(pos=2, time="14:30")


def test_resumed_message_in_both_personalities():
    for persona in ("pochi", "normal", "robot", "alien"):
        with M.speaking(persona):
            assert M.RESUMED and "{" not in M.RESUMED


def test_no_pet_stuff_or_normie_faces_anywhere():
    from pochi.bot import identity
    texts = []
    for mod in (pochi, normal, robot, alien):
        for v in vars(mod).values():
            texts += [v] if isinstance(v, str) else list(v) if isinstance(v, tuple) else []
    texts += [identity.NAME, identity.SHORT_DESCRIPTION, identity.DESCRIPTION]
    texts += [d for _, d in identity.ADMIN_COMMANDS]
    for t in texts:
        for bad in ("🐾", "🐶", "🦴", ">_<", "fetch", "sniff", "good girl"):
            assert bad not in t.lower(), (bad, t)


def test_pochi_picks_a_line_from_a_pool_and_keeps_it_for_the_job():
    from pochi.bot.status import stage_text
    assert isinstance(pochi.DOWNLOADING, tuple) and len(pochi.DOWNLOADING) >= 8
    with M.speaking("pochi"):
        first = stage_text("downloading", seed="JOB111")
        assert first in pochi.DOWNLOADING
        assert all(stage_text("downloading", seed="JOB111") == first for _ in range(5))   # steady per job
        picks = {stage_text("downloading", seed=f"J{i}") for i in range(60)}
        assert len(picks) >= 5                                                            # but varied
        for stage, pool in (("processing", pochi.PROCESSING), ("compressing", pochi.COMPRESSING),
                            ("sending", pochi.SENDING)):
            assert stage_text(stage, seed="X") in pool
    with M.speaking("normal"):
        assert stage_text("downloading", seed="JOB111") == normal.DOWNLOADING


def test_progress_bar_is_hearts_for_pochi_and_plain_for_normal():
    from pochi.bot.status import progress_bar
    with M.speaking("pochi"):
        assert progress_bar(42) == "💗💗💗💗🤍🤍🤍🤍🤍🤍 42%"
    with M.speaking("normal"):
        assert progress_bar(42) == "▰▰▰▰▱▱▱▱▱▱ 42%"


POOLED = ["QUEUED", "QUEUED_IG_AT", "QUEUED_EXACT", "DOWNLOADING", "PROCESSING", "COMPRESSING", "SENDING", "WORKING",
          "RECORDING", "RESUMED", "UNSUPPORTED", "NOT_FOUND", "TIMED_OUT", "DOWNLOAD_FAILED", "TOO_BIG",
          "TOO_BIG_TO_DOWNLOAD", "TOO_LONG_EVEN_COMPRESSED", "UNKNOWN_LENGTH", "COOLING_DOWN", "SITE_PAUSED",
          "PRIVATE_NETWORK", "BUG", "TELEGRAM_REFUSED", "INTERRUPTED", "TRIM_USAGE", "TRIM_ORDER", "TRIM_PAST_END",
          "NO_VIDEO_TO_EDIT", "NOT_A_VIDEO", "EDIT_TOO_BIG", "TRY_LIVE", "NOT_LIVE", "LIVE_USAGE", "NO_AUDIO",
          "AUDIO_TOO_LONG", "AUDIO_USAGE", "PRIVATE_BOT", "UNKNOWN_COMMAND", "NO_LINK", "WELCOME", "START",
          "MILESTONE", "SHARE_PROMPT", "SHARED", "SHARE_ALREADY", "SHARE_EXPIRED",
          "SHARE_NOT_ALLOWED", "SHARE_FAILED", "SHARE_NO_CHANNEL"]


def test_every_pochi_message_has_a_pool_of_ten():
    for k in POOLED:
        v = getattr(pochi, k)
        assert isinstance(v, tuple) and len(v) >= 10 and len(set(v)) == len(v), k


def test_reading_a_pooled_message_gives_one_of_its_lines():
    with M.speaking("pochi"):
        assert M.NOT_FOUND in pochi.NOT_FOUND
        assert M.pool("NOT_FOUND") == pochi.NOT_FOUND
        assert M.queue_message(2, None, 0) in [l.format(pos=2) for l in pochi.QUEUED]
        assert M.trim_past_end("0:45") in [l.format(length="0:45") for l in pochi.TRIM_PAST_END]
        assert M.queued_exact(1) in [l.format(pos=1) for l in pochi.QUEUED_EXACT]
    with M.speaking("normal"):
        assert M.NOT_FOUND == normal.NOT_FOUND and M.pool("NOT_FOUND") == (normal.NOT_FOUND,)


def test_timed_out_says_the_real_minutes():
    for line in pochi.TIMED_OUT:
        assert "{mins}" in line
    assert "{mins}" in normal.TIMED_OUT


def test_unknown_length_always_says_mb():
    for line in pochi.UNKNOWN_LENGTH:
        assert "{limit} MB" in line, line


@pytest.mark.parametrize("mod", [robot, alien])
def test_extra_personas_have_every_message_with_the_same_placeholders(mod):
    p, r = _texts(pochi), _texts(mod)
    assert set(p) == set(r)
    for k in p:
        want = _fields(p[k][0] if isinstance(p[k], tuple) else p[k])
        for line in (r[k] if isinstance(r[k], tuple) else (r[k],)):
            assert _fields(line) == want, (k, line)


@pytest.mark.parametrize("mod", [robot, alien])
def test_extra_personas_have_a_pool_of_ten_for_every_pooled_message(mod):
    for k in POOLED:
        v = getattr(mod, k)
        assert isinstance(v, tuple) and len(v) >= 10 and len(set(v)) == len(v), k


def test_robot_is_registered_and_cycles_last():
    assert M.ORDER == ("pochi", "normal", "robot", "alien")
    assert M.PERSONA_NAMES["robot"] == "Pochi-Bot 🤖"
    with M.speaking("robot"):
        assert M.NOT_FOUND in robot.NOT_FOUND
        assert stage_text("downloading", seed="J1") in robot.DOWNLOADING
        _, rows = settings_view({"tiktok_music": False, "delete_link": True, "spoiler": True}, persona="robot")
    assert rows[-1] == [("🎭 Talks like: Pochi-Bot 🤖", "persona:next")]


def test_robot_progress_bar_is_blocks():
    from pochi.bot.status import progress_bar
    with M.speaking("robot"):
        assert progress_bar(42) == "████░░░░░░ 42%"


def test_robot_timeouts_say_the_real_minutes_and_sizes_say_mb():
    assert all("{mins}" in line and "5" not in line for line in robot.TIMED_OUT)
    assert all("{limit} MB" in line for line in robot.UNKNOWN_LENGTH)


def test_alien_is_registered_last_and_uses_saucers():
    from pochi.bot.status import progress_bar
    assert M.PERSONA_NAMES["alien"] == "Alien Pochi 👽"
    with M.speaking("alien"):
        assert M.NOT_FOUND in alien.NOT_FOUND
        assert progress_bar(42) == "🛸🛸🛸🛸🌑🌑🌑🌑🌑🌑 42%"
        _, rows = settings_view({"tiktok_music": False}, persona="alien")
    assert rows[-1] == [("🎭 Talks like: Alien Pochi 👽", "persona:next")]


def test_alien_timeouts_say_the_real_minutes_and_sizes_say_mb():
    assert all("{mins}" in line and "5" not in line for line in alien.TIMED_OUT)
    assert all("{limit} MB" in line for line in alien.UNKNOWN_LENGTH)


def test_alien_glyphs_never_replace_the_meaning():
    """Every line still has plain English next to its alien word."""
    import re
    for k, v in _texts(alien).items():
        if k in ("FAILED_PREFIX", "PROGRESS_ON", "PROGRESS_OFF"):
            continue
        for line in (v if isinstance(v, tuple) else (v,)):
            words = re.findall(r"[A-Za-z]{3,}", re.sub(r"\{\w+\}", "", line))
            assert len(words) >= 1, (k, line)


def test_settings_menu_is_plain_for_everyone():
    """Personalities are for downloads; the settings menu reads the same (plain) in all of them."""
    from pochi.bot import prefs
    values = {"tiktok_music": False, "delete_link": True, "spoiler": False, "milestones": True}
    views = []
    for persona in M.ORDER:
        with M.speaking(persona):
            views.append(settings_view(values, persona="pochi"))
    assert all(v == views[0] for v in views)
    text, rows = views[0]
    assert text.startswith("⚙️ Your settings") and "uwu" not in text and "~" not in text
    assert rows[0] == [("🎵 TikTok music  ⚪", "pref:tiktok_music")]
    assert prefs.SAVED == "Saved."
    for mod in (pochi, normal, robot, alien):   # the menu's words live in prefs.py now, not per personality
        for key in ("SETTINGS_TITLE", "SETTINGS_GUIDE", "PREF_SPOILER", "PERSONA_BUTTON", "SETTING_SAVED"):
            assert not hasattr(mod, key), (mod.__name__, key)


@pytest.mark.parametrize("persona", ["pochi", "normal", "robot", "alien"])
def test_help_shows_how_to_record_a_shorter_live(persona):
    with M.speaking(persona):
        assert "/live link 1:00" in M.help_text(is_admin=False)


@pytest.mark.parametrize("persona", ["pochi", "normal", "robot", "alien"])
def test_help_explains_forwarding_and_the_tidy_chat(persona):
    with M.speaking(persona):
        text = M.help_text(is_admin=False).lower()
    assert "forward" in text and "minute" in text


@pytest.mark.parametrize("persona", ["pochi", "normal", "robot", "alien"])
def test_help_explains_stopping_a_live_early(persona):
    with M.speaking(persona):
        text = M.help_text(is_admin=False)
    assert "/livestop" in text and "Stop and send" in text


def test_livestop_is_in_the_command_menu():
    from pochi.bot import identity
    assert "livestop" in [c for c, _ in identity.USER_COMMANDS]


def test_pochi_is_sweet_everywhere_not_bratty():
    """Same voice as her AI chat: sweet, bubbly, a little dramatic about working hard, never rude."""
    rude = ("baka", "hmph", "🙄", "😤", "nice try", "i refuse", "ugh", "excuse me", "patience is a virtue",
            "being mean", "not that i care", "stop looking", "don't stare", "u owe me", "don't say i never",
            "ur welcome 💅", "behave urself", "stop that", "(￣^￣)", "pa'")
    for key, value in _texts(pochi).items():
        for line in (value if isinstance(value, tuple) else (value,)):
            for word in rude:
                import re
                assert not re.search(r"(?<![a-z])" + re.escape(word) + r"(?![a-z])", line.lower()), (key, word, line)
