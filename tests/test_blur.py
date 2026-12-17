"""🌫️ Spoiler blur, three ways: off, always, or per video (a 🕵️‍♀️ Blur button under each download for a minute;
tapping it swaps the media for the same file blurred, and tapping again unblurs it)."""
import asyncio

import pytest

from pochi.bot.blur import BlurOffers
from pochi.bot.prefs import Prefs, settings_view
from pochi.delivery.telegram import SentFile
from pochi.storage.db import Database

pytestmark = pytest.mark.anyio


@pytest.fixture
async def db(tmp_path):
    d = await Database.open(tmp_path / "b.db")
    yield d
    await d.close()


# ---- the setting ---------------------------------------------------------------------------------

async def test_the_switch_cycles_off_always_per_video(db):
    p = Prefs(db)
    assert await p.spoiler_mode(5) == "off"
    assert await p.next_spoiler(5) == "always" and await p.get(5, "spoiler") is True
    assert await p.next_spoiler(5) == "ask" and await p.get(5, "spoiler") is False   # per video: sent clear
    assert await p.next_spoiler(5) == "off"


async def test_an_old_on_still_means_always(db):
    await db.pref_set(5, "spoiler", "1")
    assert await Prefs(db).spoiler_mode(5) == "always"


def test_the_menu_shows_the_three_states():
    for mode, mark in (("off", "⚪"), ("always", "🟢"), ("ask", "🕵️‍♀️")):
        text, rows = settings_view({}, spoiler=mode, page="dl")
        assert (f"🌫️ Spoiler blur  {mark}", "pref:spoiler") in [b for r in rows for b in r]
    assert "🕵️‍♀️ you choose" in text


# ---- the 🕵️‍♀️ button -------------------------------------------------------------------------------

class Api:
    def __init__(self):
        self.calls = []

    async def edit_media(self, chat_id, message_id, kind, file_id, caption, spoiler, buttons=None):
        self.calls.append(("media", message_id, file_id, caption, spoiler, buttons))

    async def add_buttons(self, chat_id, message_id, rows):
        self.calls.append(("buttons", message_id, rows))

    async def send_text(self, chat_id, text, reply_to=None, buttons=None):
        self.calls.append(("text", text, buttons))
        return 900

    async def delete(self, chat_id, message_id):
        self.calls.append(("delete", message_id))


def offers(api, clock=None):
    return BlurOffers(api, clock=clock or (lambda: 0.0))


async def test_one_video_gets_a_button_that_blurs_and_unblurs_it():
    api = Api()
    b = offers(api)
    tok = b.offer(5, [SentFile("video", "F1", 10)], "🎵 cap")
    assert b.rows(tok) == [[("🕵️‍♀️ Blur", f"blur:{tok}")]]
    assert await b.toggle(tok, 5) is True
    assert api.calls[-1] == ("media", 10, "F1", "🎵 cap", True, [[("🕵️‍♀️ Blur", f"blur:{tok}")]])
    assert await b.toggle(tok, 5) is False                       # tap again: clear
    assert api.calls[-1][4] is False


async def test_an_album_is_blurred_all_at_once_and_keeps_its_caption_on_the_first():
    api = Api()
    b = offers(api)
    files = [SentFile("photo", "P1", 20), SentFile("video", "V2", 21), SentFile("audio", "A3", 22)]
    tok = b.offer(5, files, "cap")
    await b.toggle(tok, 5)
    media = [c for c in api.calls if c[0] == "media"]
    assert [(c[1], c[3], c[4]) for c in media] == [(20, "cap", True), (21, None, True)]   # audio can't blur


async def test_nothing_to_blur_means_no_button():
    assert offers(Api()).offer(5, [SentFile("audio", "A1", 10)], "cap") is None


async def test_only_the_person_who_got_it_can_blur_it():
    api = Api()
    b = offers(api)
    tok = b.offer(5, [SentFile("video", "F1", 10)], None)
    assert await b.toggle(tok, 6) is None and api.calls == []


async def test_blurring_puts_back_every_button_that_is_showing():
    """Swapping the video drops its buttons; the 🔘 board says which were there (📢, 📱, 🎧, 🕵️‍♀️)."""
    wa = [[("📱 WhatsApp?", "wa:info")]]

    class Board:
        async def current(self, chat_id, message_id):
            return wa + [[("🕵️‍♀️ Blur", "blur:x")]]
    api = Api()
    b = BlurOffers(api, clock=lambda: 0.0, buttons=Board())
    tok = b.offer(5, [SentFile("video", "F1", 10)], None)
    await b.toggle(tok, 5)
    assert api.calls[-1][5] == wa + [[("🕵️‍♀️ Blur", "blur:x")]]


async def test_an_old_offer_is_too_late():
    now = [0.0]
    b = offers(Api(), clock=lambda: now[0])
    tok = b.offer(5, [SentFile("video", "F1", 10)], None)
    now[0] += 3600
    assert await b.toggle(tok, 5) is None
