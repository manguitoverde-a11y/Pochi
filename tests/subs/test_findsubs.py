"""💬 Find subtitles: a button under torrent movies/episodes; tap it and they get burned in, in your language."""
import pytest

from pochi.delivery.telegram import SentFile
from pochi.findsubs import FindSubs
from pochi.storage.db import Database

pytestmark = pytest.mark.anyio


class Api:
    def __init__(self):
        self.sent, self.edits = [], []

    async def send_text(self, chat_id, text, reply_to=None, buttons=None):
        self.sent.append((text, buttons))
        return 900 + len(self.sent)

    async def edit_text(self, chat_id, mid, text, buttons=None):
        self.edits.append((mid, text))


class Subs:
    def __init__(self, found=None, text="1\n00:00:01,000 --> 00:00:02,000\nHola\n", left=4, linked=True):
        self.found, self.text, self.left, self.linked, self.searched = found, text, left, linked, []

    def connected(self):
        return self.linked

    async def search(self, fingerprint, name, lang):
        self.searched.append((fingerprint, name, lang))
        return self.found

    async def download(self, file_id):
        return self.text, self.left


class Job:
    def __init__(self, payload):
        self.id, self.user_id, self.chat_id, self.message_id, self.payload = "J1", 7, 7, 3, payload


@pytest.fixture
async def setup(tmp_path):
    db = await Database.open(tmp_path / "f.db")
    api, subs, queued = Api(), Subs(found={"file_id": 5, "file_name": "x.srt", "exact": True}), []

    async def queue_burn(**kw):
        queued.append(kw)
    yield FindSubs(db, api, subs, queue_burn), api, subs, queued
    await db.close()


async def test_one_video_gets_a_button(setup):
    f, api, subs, queued = setup
    job = Job({"find_subs": [{"hash": "abc", "name": "John Wick 2014"}]})
    rows = await f.offer(job, [SentFile("video", "FILE1", 40)])
    assert rows and rows[0][0][0] == "💬 Find subtitles" and rows[0][0][1].startswith("fs:")


async def test_no_key_or_no_info_means_no_button(setup):
    f, api, subs, queued = setup
    assert await f.offer(Job({}), [SentFile("video", "F", 40)]) == []
    subs.linked = False
    assert await f.offer(Job({"find_subs": [{"hash": "a", "name": "n"}]}), [SentFile("video", "F", 40)]) == []


async def test_a_season_gets_one_note_with_a_button_per_episode(setup):
    f, api, subs, queued = setup
    job = Job({"find_subs": [{"hash": "a", "name": "Show S01E01"}, None, {"hash": "c", "name": "Show S01E03"}]})
    rows = await f.offer(job, [SentFile("video", f"F{i}", 40 + i) for i in range(3)] + [SentFile("photo", "P", 50)])
    assert rows == []
    text, buttons = api.sent[-1]
    assert "Find subtitles" in text and [b[0][0] for b in buttons] == ["💬 Show S01E01", "💬 Show S01E03"]


async def test_tapping_finds_them_in_your_language_and_burns_them(setup):
    f, api, subs, queued = setup
    rows = await f.offer(Job({"find_subs": [{"hash": "abc", "name": "John Wick 2014"}]}),
                         [SentFile("video", "FILE1", 40)])
    note = await f.tap(rows[0][0][1], user_id=7, lang="es")
    assert subs.searched == [("abc", "John Wick 2014", "es")]
    assert queued == [{"chat_id": 7, "user_id": 7, "video_message_id": 40, "file_id": "FILE1",
                       "subs_text": subs.text, "status_message_id": 901, "video_name": "John Wick 2014",
                       "lang": "es", "caption": ""}]
    assert "Spanish" in api.edits[-1][1] and "4 left today" in api.edits[-1][1]
    assert "Spanish" in note


async def test_nothing_found_says_so_and_points_to_subs(setup):
    f, api, subs, queued = setup
    subs.found = None
    rows = await f.offer(Job({"find_subs": [{"hash": "abc", "name": "Rare film"}]}), [SentFile("video", "F", 40)])
    await f.tap(rows[0][0][1], user_id=7, lang="pt")
    assert queued == [] and "No Portuguese subtitles" in api.edits[-1][1] and "/subs" in api.edits[-1][1]


async def test_old_buttons_and_other_peoples_buttons(setup):
    f, api, subs, queued = setup
    assert "old" in (await f.tap("fs:nope", user_id=7, lang="es")).lower()
    rows = await f.offer(Job({"find_subs": [{"hash": "abc", "name": "x"}]}), [SentFile("video", "F", 40)])
    assert "yours" in (await f.tap(rows[0][0][1], user_id=8, lang="es")).lower() and queued == []


async def test_the_boss_sees_the_button_even_before_connecting(tmp_path):
    """Not connected yet: the boss still gets 💬, and tapping it says how to connect (no silent hiding)."""
    from pochi.text.messages import SUBS_NOT_CONNECTED as NOT_CONNECTED
    db = await Database.open(tmp_path / "b.db")
    subs = Subs(linked=False)

    async def queue_burn(**kw):
        pass
    f = FindSubs(db, Api(), subs, queue_burn, boss_id=7)
    rows = await f.offer(Job({"find_subs": [{"hash": "a", "name": "n"}]}), [SentFile("video", "F", 40)])
    assert rows and rows[0][0][0] == "💬 Find subtitles"
    assert await f.check(rows[0][0][1], 7) == NOT_CONNECTED and "/opensubs" in NOT_CONNECTED
    await db.close()


async def test_why_there_is_no_button_goes_in_the_log(setup, caplog):
    import logging
    f, api, subs, queued = setup
    caplog.set_level(logging.INFO)
    await f.offer(Job({"find_subs": [None]}), [SentFile("video", "F", 40)])
    subs.linked = False
    await f.offer(Job({"find_subs": [{"hash": "a", "name": "n"}]}), [SentFile("video", "F", 40)])
    text = caplog.text
    assert "Find subtitles: no button, subtitles already came with it" in text
    assert "Find subtitles: no button, OpenSubtitles not connected (/opensubs)" in text
    assert all(ord(c) < 128 for c in text)


async def test_the_status_message_stays_while_it_burns(setup):
    """It's sent from a button tap, and those replies vanish after a minute: a 76-min burn needs it to stay."""
    from pochi.bot.autodelete import tidying
    f, api, subs, queued = setup
    rows = await f.offer(Job({"find_subs": [{"hash": "abc", "name": "Film"}]}), [SentFile("video", "F", 40)])
    with tidying(7, None, tidy=True) as t:
        await f.tap(rows[0][0][1], user_id=7, lang="es")
    assert queued and t.keep


async def test_tapping_twice_fast_searches_once(setup):
    """A double tap must not spend two of the 5 daily downloads, or burn the movie twice."""
    import asyncio
    from pochi.text.messages import SUBS_ALREADY as ALREADY
    f, api, subs, queued = setup
    rows = await f.offer(Job({"find_subs": [{"hash": "abc", "name": "Film"}]}), [SentFile("video", "F", 40)])
    first, second = await asyncio.gather(f.tap(rows[0][0][1], 7, "es"), f.tap(rows[0][0][1], 7, "es"))
    assert len(queued) == 1 and len(subs.searched) == 1 and ALREADY in (first, second)
    assert await f.check(rows[0][0][1], 7) == ALREADY       # and later taps too


async def test_the_videos_caption_rides_along_to_the_burned_copy(setup):
    f, api, subs, queued = setup
    rows = await f.offer(Job({"find_subs": [{"hash": "abc", "name": "Film"}]}), [SentFile("video", "F", 40)],
                         "🏴‍☠️ <b>Film</b>")
    await f.tap(rows[0][0][1], user_id=7, lang="en")
    assert queued[-1]["caption"] == "🏴‍☠️ <b>Film</b>"
