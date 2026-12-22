"""💕 What Pochi knows when a link arrives: their last visit, their streak, their name setting, a repeated link."""
import pytest

from pochi.bot.mood import moment_for, track_streak
from pochi.bot.prefs import Prefs
from pochi.storage.db import Database
from pochi.text import moments as MO

pytestmark = pytest.mark.anyio
DAY = 86400.0


@pytest.fixture
async def db(tmp_path):
    d = await Database.open(tmp_path / "m.db")
    yield d
    await d.close()


async def test_streaks_grow_by_day_and_reset_after_a_gap(db):
    t = 1_800_000_000.0
    assert await track_streak(db, 5, t) == (1, True)
    assert await track_streak(db, 5, t + 60) == (1, False)          # same day: not new
    assert await track_streak(db, 5, t + DAY) == (2, True)
    assert await track_streak(db, 5, t + 2 * DAY) == (3, True)
    assert await track_streak(db, 5, t + 5 * DAY) == (1, True)      # a gap: starts over
    assert await track_streak(db, 6, t) == (1, True)                # everyone has their own


async def test_the_concierge_has_no_moments_but_the_streak_still_counts(db):
    prefs = Prefs(db)
    line = await moment_for(db, prefs, user_id=5, name="Saul", url="https://x.com/a/1", is_boss=False,
                            persona="normal", now=1_800_000_000.0, repeated=False, rng=Always())
    assert line is None and await track_streak(db, 5, 1_800_000_000.0 + 60) == (1, False)


async def test_pochi_uses_what_she_knows(db):
    prefs = Prefs(db)
    t = 1_800_000_000.0
    await db.user_seen(5, t - 10 * DAY, request=True)
    line = await moment_for(db, prefs, user_id=5, name="Saul", url="https://x.com/a/1", is_boss=False,
                            persona="pochi", now=t, repeated=False, rng=Always())
    assert line in [l.format(name="saul") for l in MO.BACK["week"]]


async def test_name_off_means_pet_names_only(db):
    prefs = Prefs(db)
    await prefs.toggle(5, "use_name")
    assert await prefs.get(5, "use_name") is False
    line = await moment_for(db, prefs, user_id=5, name="Saul", url="https://x.com/a/1", is_boss=False,
                            persona="pochi", now=1_800_000_000.0, repeated=True, rng=Named())
    assert "saul" not in (line or "")


def test_thanks_are_spotted():
    from pochi.bot.faq import is_thanks
    for t in ("thanks!", "thank u pochi", "ty", "tysm", "gracias", "muchas gracias pochi", "ily", "love u"):
        assert is_thanks(t), t
    for t in ("how do i trim", "typing", "thanksgiving video?", "https://x.com/a"):
        assert not is_thanks(t), t


def test_both_voices_answer_thanks():
    from pochi.text import messages as M
    with M.speaking("pochi"):
        assert M.THANKED
    with M.speaking("normal"):
        assert "!" not in M.THANKED


class Always:
    def random(self):
        return 0.0

    def choice(self, seq):
        return seq[0]


class Named(Always):
    """Repeated-link lines don't use a name; make them name someone to be sure."""
    def choice(self, seq):
        return seq[0]


async def test_her_english_moments_rest_while_she_speaks_spanish(db, monkeypatch):
    """🌐 Holidays, streaks and welcome-backs are written in English only: Spanish chats don't get them yet."""
    from pochi.text import messages as M
    monkeypatch.setattr(M, "language", "es")
    prefs = Prefs(db)
    t = 1_800_000_000.0
    await db.user_seen(5, t - 10 * DAY, request=True)
    line = await moment_for(db, prefs, user_id=5, name="Saul", url="https://x.com/a/1", is_boss=False,
                            persona="pochi", now=t, repeated=False, rng=Always())
    assert line is None and await track_streak(db, 5, t + 60) == (1, False)   # the streak still counts
