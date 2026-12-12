"""🎲 Daily personality: when the boss turns it on, everyone gets the same personality each day
(Pochi, Pochi-Bot or Alien Pochi, never the same twice in a row), except people who picked Normal."""
import time

import pytest

from vid_down.bot.prefs import ROTATION, Prefs, boss_view, settings_view
from vid_down.storage.db import Database
from vid_down.text import messages as M


@pytest.fixture
async def db(tmp_path):
    d = await Database.open(tmp_path / "p.db")
    yield d
    await d.close()


class Clock:
    def __init__(self):
        self.now = time.mktime((2026, 12, 12, 9, 0, 0, 0, 0, -1))

    def __call__(self):
        return self.now

    def next_day(self):
        self.now += 24 * 3600


@pytest.mark.anyio
async def test_off_by_default_and_everyone_keeps_their_pick(db):
    p = Prefs(db, clock=Clock())
    assert await p.daily() is False
    await p.next_persona(1)                       # → normal
    await p.next_persona(1)                       # → robot
    assert await p.persona(1) == "robot"
    assert await p.persona(2) == "pochi"


@pytest.mark.anyio
async def test_on_everyone_gets_the_same_one_each_day(db):
    p = Prefs(db, clock=Clock())
    await p.set_daily(True)
    await p.db.pref_set(1, "persona", "robot")
    await p.db.pref_set(2, "persona", "alien")
    today = await p.persona(1)
    assert today in ROTATION and "normal" not in ROTATION
    assert await p.persona(2) == today == await p.persona(3) == await p.today()
    assert await Prefs(db, clock=p.clock).persona(1) == today   # stored: same after a restart


@pytest.mark.anyio
async def test_normal_people_are_left_alone(db):
    p = Prefs(db, clock=Clock())
    await p.set_daily(True)
    await p.db.pref_set(1, "persona", "normal")
    assert await p.persona(1) == "normal"


@pytest.mark.anyio
async def test_changes_at_midnight_and_never_repeats_two_days_in_a_row(db):
    clock = Clock()
    p = Prefs(db, clock=clock)
    await p.set_daily(True)
    days = []
    for _ in range(30):
        days.append(await p.today())
        assert await p.today() == days[-1]       # steady through the day
        clock.next_day()
    assert all(a != b for a, b in zip(days, days[1:]))
    assert set(days) == set(ROTATION)
    for i in range(0, 30, 3):                    # every 3 days, each one shows up once
        assert sorted(days[i:i + 3]) == sorted(ROTATION)


@pytest.mark.anyio
async def test_button_switches_between_daily_and_normal_while_on(db):
    p = Prefs(db, clock=Clock())
    await p.set_daily(True)
    assert await p.next_persona(1) == "normal"
    assert await p.next_persona(1) == await p.today()   # back to the daily one
    assert await p.next_persona(1) == "normal"


def test_settings_button_says_daily_and_todays_pick():
    _, rows = settings_view({}, persona="alien", daily=True)
    assert rows[-1] == [("🎭 Talks like: 🎲 Daily (today: Alien Pochi 👽)", "persona:next")]
    _, rows = settings_view({}, persona="normal", daily=True)
    assert rows[-1] == [("🎭 Talks like: Normal 💬", "persona:next")]


def test_boss_page_has_the_daily_switch():
    text, rows = boss_view(40, 3, daily=True)
    assert ("🎲 Daily personality  🟢", "daily:toggle") in [b for row in rows for b in row]
    assert "Normal" in text
    _, rows = boss_view(40, 3, daily=False)
    assert ("🎲 Daily personality  ⚪", "daily:toggle") in [b for row in rows for b in row]


def test_rotation_is_the_three_characters():
    assert ROTATION == ("pochi", "robot", "alien")
    assert all(name in M.PERSONAS for name in ROTATION)
