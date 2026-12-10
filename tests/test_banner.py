import time
from vid_down.banner import cookie_line, startup_lines

DAY = 86400


def test_cookie_line_states():
    now = time.time()
    assert cookie_line("Instagram", None, False, now) == "Instagram cookie: missing (runs without login)"
    assert cookie_line("Reddit", None, True, now) == "Reddit cookie: OK"
    assert cookie_line("X", now + 40 * DAY, True, now) == "X cookie: OK, expires in 40 days"
    assert cookie_line("X", now - DAY, True, now) == "X cookie: EXPIRED - send a new one with /cookies"


def test_startup_lines_are_ascii_and_cover_everything():
    lines = startup_lines(bot="@vidbot", users=4, cookies=["Reddit cookie: OK"],
                          ram="RAM disk OK (1.9 GB free)", channel="My Channel")
    text = "\n".join(lines)
    assert text.isascii()
    for part in ("Pochi", "@vidbot", "4 users", "Reddit cookie: OK", "RAM disk OK", "My Channel", "Ready"):
        assert part in text
    assert "none linked" in "\n".join(startup_lines("@b", 1, [], "x", None))


def test_channel_title_with_emoji_stays_ascii():
    text = "\n".join(startup_lines("@b", 1, [], "x", "Memes 🔥 Ñoño"))
    assert text.isascii() and "Memes" in text
