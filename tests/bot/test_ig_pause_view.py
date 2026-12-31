"""⏸️ The boss's switch for her Instagram account, in /settings."""
from pochi.bot.prefs import boss_view


def test_the_switch_shows_and_says_why():
    text, rows = boss_view(40, 3)
    assert ("⏸️ Pause IG account", "igp:toggle") in [b for row in rows for b in row]
    text, rows = boss_view(40, 3, ig_paused="auto")
    assert "paused by a warning" in text and "public posts still work" in text
    assert ("▶️ Resume IG account", "igp:toggle") in [b for row in rows for b in row]
    assert "paused by you" in boss_view(40, 3, ig_paused="boss")[0]
