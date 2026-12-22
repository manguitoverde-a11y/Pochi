"""The one rule for buttons under a download: each group either stays or goes after a while, and the
timers live in the database, so a restart or /update never leaves a button behind."""
import pathlib
import re

import pytest

from pochi.bot.buttons import Buttons, brief, stay
from pochi.storage.db import Database

WA = [[("📱 WhatsApp?", "wa:info")]]
SHARE = [[("📢 Share", "share:t")]]
AUDIO = [[("🎧 Just the audio", "au:t")]]
BLUR = [[("🕵️‍♀️ Blur", "blur:t")]]


@pytest.fixture
async def db(tmp_path):
    d = await Database.open(tmp_path / "b.db")
    yield d
    await d.close()


class Api:
    def __init__(self):
        self.calls = []

    async def add_buttons(self, chat_id, message_id, rows):
        self.calls.append((chat_id, message_id, rows))


class Clock:
    def __init__(self):
        self.now = 1000.0

    def __call__(self):
        return self.now


@pytest.mark.anyio
async def test_all_groups_show_at_once_in_order(db):
    api = Api()
    await Buttons(db, api).put(5, 10, brief(SHARE, 30), stay(WA), brief(AUDIO), brief(BLUR))
    assert api.calls == [(5, 10, [SHARE[0] + WA[0], AUDIO[0] + BLUR[0]])]   # short ones side by side


@pytest.mark.anyio
async def test_each_group_leaves_on_its_own_time_and_stays_stay(db):
    api, clock = Api(), Clock()
    b = Buttons(db, api, clock=clock)
    await b.put(5, 10, brief(SHARE, 30), stay(WA), brief(AUDIO))
    clock.now += 31
    await b.sweep()
    assert api.calls[-1] == (5, 10, [WA[0] + AUDIO[0]])
    clock.now += 30
    await b.sweep()
    assert api.calls[-1] == (5, 10, WA)
    n = len(api.calls)
    clock.now += 3600
    await b.sweep()
    assert len(api.calls) == n                       # nothing left to do: no more edits


@pytest.mark.anyio
async def test_a_restart_in_the_middle_still_removes_them(db):
    clock = Clock()
    await Buttons(db, Api(), clock=clock).put(5, 10, stay(WA), brief(AUDIO))
    api = Api()
    fresh = Buttons(db, api, clock=clock)            # after /update: same database, new Pochi
    clock.now += 61
    await fresh.sweep()
    assert api.calls == [(5, 10, WA)]


@pytest.mark.anyio
async def test_only_stays_means_nothing_saved(db):
    api = Api()
    b = Buttons(db, api)
    await b.put(5, 10, stay(WA), brief([]))
    assert api.calls == [(5, 10, WA)]
    assert await db.kv_get("buttons") in (None, "{}")


@pytest.mark.anyio
async def test_no_buttons_at_all_means_no_edit(db):
    api = Api()
    await Buttons(db, api).put(5, 10, stay([]), brief([]))
    assert api.calls == []


@pytest.mark.anyio
async def test_what_is_showing_now_can_be_asked(db):
    """🕵️‍♀️ Blur swaps the video, and Telegram needs the buttons again: it asks the board."""
    clock = Clock()
    b = Buttons(db, Api(), clock=clock)
    await b.put(5, 10, stay(WA), brief(BLUR))
    assert await b.current(5, 10) == [WA[0] + BLUR[0]]
    clock.now += 61
    assert await b.current(5, 10) == WA
    assert await b.current(5, 99) is None             # never seen


def test_nothing_else_sets_buttons_on_its_own():
    """The rule for every future feature: buttons under a message go through bot/buttons.py."""
    root = pathlib.Path(__file__).resolve().parents[2] / "pochi"
    allowed = {"bot/buttons.py", "delivery/aiogram_api.py"}
    bad = []
    for path in root.rglob("*.py"):
        rel = path.relative_to(root).as_posix()
        if rel in allowed:
            continue
        for n, line in enumerate(path.read_text().splitlines(), 1):
            if re.search(r"\.add_buttons\(|edit_message_reply_markup\(|def hide_later|HIDE_AFTER_S", line) \
                    and not line.lstrip().startswith("async def add_buttons"):
                bad.append(f"{rel}:{n}: {line.strip()}")
    assert bad == [], "use bot/buttons.py (stay/brief) instead:\n" + "\n".join(bad)


class Msg:
    """What Telegram hands a button tap: the message, with the buttons it has right now."""
    def __init__(self, chat_id, message_id, rows):
        self.chat = type("C", (), {"id": chat_id})()
        self.message_id = message_id
        btn = lambda t, d: type("B", (), {"text": t, "callback_data": d})()   # noqa: E731
        self.reply_markup = type("K", (), {"inline_keyboard": [[btn(t, d) for t, d in row] for row in rows]})()


@pytest.mark.anyio
async def test_a_tapped_button_goes_and_the_rest_stay(db):
    """📱 / 💬 / 🎧 are used once: tapping one takes it off, the others stay."""
    api = Api()
    b = Buttons(db, api)
    await b.tapped(Msg(5, 10, WA + AUDIO), "wa:info")
    assert api.calls == [(5, 10, AUDIO)]


@pytest.mark.anyio
async def test_a_tapped_button_doesnt_come_back_when_a_brief_one_leaves(db):
    api, clock = Api(), Clock()
    b = Buttons(db, api, clock=clock)
    await b.put(5, 10, stay(WA), brief(AUDIO))
    await b.tapped(Msg(5, 10, WA + AUDIO), "wa:info")
    clock.now += 61
    await b.sweep()
    assert api.calls[-1] == (5, 10, [])               # 🎧 left on time, 📱 didn't come back


@pytest.mark.anyio
async def test_the_last_button_tapped_leaves_no_buttons(db):
    api = Api()
    await Buttons(db, api).tapped(Msg(5, 10, AUDIO), "au:t")
    assert api.calls == [(5, 10, [])]


def test_short_buttons_share_a_line_and_long_ones_keep_their_own():
    """🔘 Two or three short buttons fit on one line; a long one would be cut off, so it gets its own."""
    from pochi.bot.buttons import pack
    assert pack(SHARE + BLUR) == [SHARE[0] + BLUR[0]]
    assert pack([[("📢 Compartir", "s")], [("🕵️‍♀️ Blur", "b")]]) == [[("📢 Compartir", "s"), ("🕵️‍♀️ Blur", "b")]]
    long = [[("💬 Find subtitles for: The Very Long Movie Name", "x")]]
    assert pack(SHARE + long + BLUR) == [SHARE[0], long[0], BLUR[0]]
    picker = [[("A", "1"), ("B", "2")]]                      # a row that already has several stays as it is
    assert pack(picker + SHARE) == [picker[0], SHARE[0]]
