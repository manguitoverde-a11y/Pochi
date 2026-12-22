"""🎧 YouTube videos come with a "Just the audio" button: one tap, the MP3 of that video."""
import pytest

from pochi.bot.audio_button import AudioButton
from pochi.delivery.telegram import SentFile
from pochi.storage.db import Database

pytestmark = pytest.mark.anyio


class Job:
    def __init__(self, site, user=7):
        self.id, self.user_id, self.chat_id, self.message_id, self.site, self.payload = "J", user, user, 3, site, {}
        self.kind = "link"


class Api:
    def __init__(self):
        self.sent = []

    async def send_text(self, chat_id, text, reply_to=None, buttons=None):
        self.sent.append((chat_id, text, reply_to))
        return 800 + len(self.sent)


class Queue:
    def __init__(self):
        self.jobs = []

    async def enqueue(self, job):
        self.jobs.append(job)

    async def counts(self):
        return 0, 0


@pytest.fixture
async def setup(tmp_path):
    db = await Database.open(tmp_path / "a.db")
    api, queue = Api(), Queue()
    yield AudioButton(db, api, queue), api, queue
    await db.close()


async def test_every_single_video_download_gets_it(setup):
    b, api, queue = setup
    for site in ("youtube", "tiktok", "instagram", "generic"):
        rows = await b.offer(Job(site), [SentFile("video", "FILE1", 40)], "cap")
        assert rows == [[("🎧 Just the audio", rows[0][0][1])]] and rows[0][0][1].startswith("au:")
    assert await b.offer(Job("youtube"), [SentFile("video", "F", 40), SentFile("video", "G", 41)], "") == []
    assert await b.offer(Job("youtube"), [SentFile("photo", "P", 40)], "") == []
    edit = Job("local")
    edit.kind = "audio"
    assert await b.offer(edit, [SentFile("video", "F", 40)], "") == []     # only for downloaded links


async def test_the_audio_keeps_the_videos_caption(setup):
    b, api, queue = setup
    rows = await b.offer(Job("tiktok"), [SentFile("video", "FILE1", 40)], "🎵 <b>@someone</b>\n<i>hi</i>")
    await b.tap(rows[0][0][1], user_id=7)
    assert queue.jobs[0].payload["caption"] == "🎵 <b>@someone</b>\n<i>hi</i>"


async def test_tapping_makes_the_mp3_of_that_video(setup):
    b, api, queue = setup
    rows = await b.offer(Job("youtube"), [SentFile("video", "FILE1", 40)], "")
    note = await b.tap(rows[0][0][1], user_id=7)
    assert "audio" in note.lower()
    job = queue.jobs[0]
    assert (job.kind, job.payload["file_id"], job.payload["keep_message"], job.message_id) == ("audio", "FILE1", True, 40)
    assert job.status_message_id == 801 and api.sent[0][2] == 40           # the status replies to the video


async def test_old_or_other_peoples_buttons(setup):
    b, api, queue = setup
    assert "old" in (await b.tap("au:nope", user_id=7)).lower()
    rows = await b.offer(Job("youtube"), [SentFile("video", "FILE1", 40)], "")
    assert "yours" in (await b.tap(rows[0][0][1], user_id=8)).lower() and queue.jobs == []


async def test_the_audio_status_stays_until_the_mp3_arrives(setup):
    from pochi.bot.autodelete import tidying
    b, api, queue = setup
    rows = await b.offer(Job("youtube"), [SentFile("video", "VID", 40)], "cap")
    with tidying(5, None, tidy=True) as t:
        await b.tap(rows[0][0][1], user_id=7)
    assert queue.jobs and t.keep


async def test_tapping_twice_fast_makes_one_mp3(setup):
    import asyncio
    from pochi.text.messages import AUDIO_ALREADY as ALREADY
    b, api, queue = setup
    rows = await b.offer(Job("youtube"), [SentFile("video", "VID", 40)], "cap")
    first, second = await asyncio.gather(b.tap(rows[0][0][1], user_id=7), b.tap(rows[0][0][1], user_id=7))
    assert len(queue.jobs) == 1 and ALREADY in (first, second)
    assert await b.tap(rows[0][0][1], user_id=7) == ALREADY
