"""🎁 Pochi Wrapped: on Dec 25 every friend gets a picture card of their year with her. Only totals exist
(no dates are kept), so the card shows downloads, favourite sites, time together and the best streak."""
import datetime as dt
import io

import pytest
from PIL import Image

from pochi.bot.mood import best_streak, track_streak
from pochi.core import wrapped as W
from pochi.storage.db import Database
from pochi.text import messages as M

pytestmark = pytest.mark.anyio
CR = dt.timezone(dt.timedelta(hours=-6))
DAY = 86400.0


def at(month, day, hour, year=2026):
    return dt.datetime(year, month, day, hour, 0, tzinfo=CR).timestamp()


@pytest.fixture
async def db(tmp_path):
    d = await Database.open(tmp_path / "w.db")
    yield d
    await d.close()


async def friend(db, uid, downloads, sites, first_seen):
    await db.user_seen(uid, first_seen, request=True, name="Ana")
    for _ in range(downloads):
        await db.user_delivered(uid, videos=1, images=0, others=0, nbytes=5_000_000)
    for site, n in sites.items():
        for _ in range(n):
            await db.stats_record(uid, site, True)


def test_it_goes_out_from_christmas_morning_until_new_year():
    assert W.due_year(at(12, 24, 20)) is None
    assert W.due_year(at(12, 25, 9)) is None
    assert W.due_year(at(12, 25, 10)) == 2026
    assert W.due_year(at(12, 31, 23)) == 2026
    assert W.due_year(at(1, 1, 10, 2027)) is None


async def test_the_best_streak_is_remembered_even_after_it_breaks(db):
    t = at(6, 1, 12)
    for d in range(4):
        await track_streak(db, 5, t + d * DAY)
    await track_streak(db, 5, t + 10 * DAY)          # a gap: starts over
    assert await best_streak(db, 5) == 4


async def test_a_friends_year_in_numbers(db):
    await friend(db, 7, 12, {"tiktok": 7, "instagram": 3, "es.pinterest.com": 2, "youtube": 1},
                 first_seen=at(3, 1, 12))
    for d in range(3):
        await track_streak(db, 7, at(5, 1, 12) + d * DAY)
    y = await W.gather(db, 7, at(12, 25, 10))
    assert y.downloads == 12 and y.videos == 12
    assert [name for name, _ in y.top_sites] == ["TikTok", "Instagram", "Pinterest"]
    assert y.days_together == (dt.date(2026, 12, 25) - dt.date(2026, 3, 1)).days
    assert y.best_streak == 3 and y.megabytes == 60


async def test_no_downloads_no_card(db):
    await db.user_seen(8, at(3, 1, 12), request=True, name="Leo")
    assert await W.gather(db, 8, at(12, 25, 10)) is None


@pytest.mark.parametrize("lang", ["en", "es"])
def test_the_card_is_a_tall_picture_in_her_language(lang, monkeypatch):
    y = W.Year(2026, downloads=1234567, videos=1000000, images=234567, megabytes=987654,
               top_sites=[("Instagram", 900000), ("Averyveryverylongsitename", 2), ("X", 1)],
               days_together=300, best_streak=42)
    monkeypatch.setattr(M, "language", lang)
    png = W.render(y, persona="pochi")
    img = Image.open(io.BytesIO(png))
    assert img.size == (1080, 1350) and img.format == "PNG"


def test_a_brand_new_friend_with_one_site_still_gets_a_nice_card():
    y = W.Year(2026, downloads=1, videos=0, images=1, megabytes=0, top_sites=[("TikTok", 1)], days_together=0,
               best_streak=1)
    assert Image.open(io.BytesIO(W.render(y, persona="normal"))).size == (1080, 1350)


class FakeApi:
    def __init__(self, fail_for=()):
        self.sent, self.fail_for = [], set(fail_for)

    async def send_card(self, chat_id, png, caption, buttons):
        if chat_id in self.fail_for:
            raise RuntimeError("blocked the bot")
        self.sent.append((chat_id, caption, buttons))


class FakePrefs:
    def __init__(self, voices=None):
        self.voices = voices or {}

    async def persona(self, uid):
        return self.voices.get(uid, "pochi")


async def test_everyone_gets_theirs_once_even_across_restarts(db):
    for uid in (1, 2, 3):
        await friend(db, uid, 2, {"tiktok": 2}, first_seen=at(1, 5, 12))
    await db.pref_set(3, W.OPT_OUT, "1")                       # 🙈 said no last year
    api = FakeApi(fail_for={2})                                # blocked Pochi: skipped, not retried forever
    now = at(12, 25, 10)
    assert await W.send_all(db, FakePrefs(), api, [1, 2, 3, 4], now) == 1
    assert [s[0] for s in api.sent] == [1]
    assert await W.send_all(db, FakePrefs(), api, [1, 2, 3, 4], now + 3600) == 0   # a restart later that day
    caption, buttons = api.sent[0][1], api.sent[0][2]
    assert caption and buttons[0][0][1] == W.OPT_OUT_BUTTON_DATA


async def test_the_opt_out_button_says_no_for_next_year(db):
    await W.opt_out(db, 9)
    assert await db.pref_get(9, W.OPT_OUT) == "1"


def test_her_wrapped_lines_exist_in_every_voice():
    for persona in ("pochi", "normal"):
        with M.speaking(persona):
            for key in ("WRAPPED_TITLE", "WRAPPED_DOWNLOADS", "WRAPPED_VIDEOS", "WRAPPED_PHOTOS", "WRAPPED_SITES",
                        "WRAPPED_DAYS", "WRAPPED_STREAK", "WRAPPED_FOOTER", "WRAPPED_CAPTION", "WRAPPED_OPT_OUT",
                        "WRAPPED_OPTED_OUT"):
                assert M.pool(key), (persona, key)
    with M.speaking("pochi"):
        assert len(M.pool("WRAPPED_CAPTION")) >= 10


async def test_everyone_invited_and_the_boss_get_one(db):
    await db.allowed_add(21, "Ana", 1, at(1, 1, 1))
    settings = type("S", (), {"admin_id": 1, "allowed_user_ids": {22}})()
    assert sorted(await W.recipients(settings, db)) == [1, 21, 22]


async def test_the_boss_can_preview_any_day(db):
    await friend(db, 1, 3, {"tiktok": 3}, first_seen=at(1, 5, 12))
    png, caption = await W.preview(db, 1, at(12, 22, 9), persona="pochi")
    assert Image.open(io.BytesIO(png)).size == (1080, 1350) and "{year}" not in caption
    assert await W.preview(db, 99, at(12, 22, 9), persona="pochi") is None
