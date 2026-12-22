"""Tidying up: commands, their replies, nudges, failed downloads and update notices disappear after a while.
Downloads and milestones stay. The list lives in the database, so a restart doesn't leave anything behind."""
import pytest

from pochi.bot.autodelete import Cleaner, finish, keep, note_sent, tidy, tidying
from pochi.bot.status import ChatStatusReporter
from pochi.core.models import Job
from pochi.storage.db import Database


@pytest.fixture
async def db(tmp_path):
    d = await Database.open(tmp_path / "c.db")
    yield d
    await d.close()


class Api:
    def __init__(self, fail=False):
        self.deleted, self.fail, self.sent = [], fail, []

    async def delete(self, chat_id, message_id):
        if self.fail:
            raise RuntimeError("message to delete not found")
        self.deleted.append((chat_id, message_id))

    async def edit_text(self, chat_id, message_id, text):
        pass

    async def send_text(self, chat_id, text, reply_to=None):
        self.sent.append(text)
        return 500 + len(self.sent)

    async def send_chat_action(self, chat_id, action):
        pass


class Clock:
    now = 1000.0

    def __call__(self):
        return self.now


@pytest.mark.anyio
async def test_deletes_when_due_and_survives_a_restart(db):
    clock, api = Clock(), Api()
    await Cleaner(db, api, 60, clock).later(5, 10, 11)
    clock.now += 59
    c = Cleaner(db, api, 60, clock)              # a new Cleaner = after a restart
    await c.sweep()
    assert api.deleted == []
    clock.now += 2
    await c.sweep()
    assert sorted(api.deleted) == [(5, 10), (5, 11)]
    await c.sweep()
    assert len(api.deleted) == 2                 # done once, then forgotten


@pytest.mark.anyio
async def test_already_gone_messages_are_forgotten_quietly(db):
    clock = Clock()
    c = Cleaner(db, Api(fail=True), 60, clock)
    await c.later(5, 10)
    clock.now += 61
    await c.sweep()
    await c.sweep()                              # no error, and not retried forever
    assert await db.cleanup_due(clock.now) == []


@pytest.mark.anyio
async def test_tapping_a_menu_button_restarts_its_timer(db):
    clock, api = Clock(), Api()
    c = Cleaner(db, api, 60, clock)
    await c.later(5, 10)
    clock.now += 50
    await c.bump(5, 10)
    await c.bump(5, 77)                          # not scheduled: nothing happens
    clock.now += 50
    await c.sweep()
    assert api.deleted == []
    clock.now += 11
    await c.sweep()
    assert api.deleted == [(5, 10)]


@pytest.mark.anyio
async def test_a_command_and_its_replies_are_tidied(db):
    clock, api = Clock(), Api()
    c = Cleaner(db, api, 60, clock)
    with tidying(5, 10, tidy=True) as t:
        note_sent("SendMessage", 5, 11)
        note_sent("SendDocument", 5, 12)         # files (like /backup) stay
        note_sent("SendMessage", 999, 13)        # another chat (a welcome, the channel): not ours to tidy
    await finish(c, t)
    clock.now += 61
    await c.sweep()
    assert sorted(api.deleted) == [(5, 10), (5, 11)]


@pytest.mark.anyio
async def test_queued_downloads_and_plain_links_are_left_alone(db):
    clock, api = Clock(), Api()
    c = Cleaner(db, api, 60, clock)
    with tidying(5, 10, tidy=True) as t:         # /audio <link>: a job was queued
        note_sent("SendMessage", 5, 11)          # its status message
        keep()
    await finish(c, t)
    with tidying(5, 20, tidy=False) as t:        # a link: not a command
        note_sent("SendMessage", 5, 21)
    await finish(c, t)
    with tidying(5, 30, tidy=False) as t:        # random chat: the nudge asks to be tidied
        note_sent("SendMessage", 5, 31)
        tidy()
    await finish(c, t)
    clock.now += 61
    await c.sweep()
    assert sorted(api.deleted) == [(5, 30), (5, 31)]


@pytest.mark.anyio
async def test_outside_a_handler_nothing_is_collected(db):
    note_sent("SendMessage", 5, 11)              # a delivery or a milestone from the worker: no error, kept


@pytest.mark.anyio
async def test_failed_downloads_are_tidied_with_their_link(db):
    clock, api = Clock(), Api()
    c = Cleaner(db, api, 60, clock)
    status = ChatStatusReporter(api, cleaner=c)
    job = Job(id="J1", user_id=1, chat_id=5, message_id=10, kind="link", payload={}, site="x", status_message_id=11)
    await status.failed(job, "it's gone")
    no_status = Job(id="J2", user_id=1, chat_id=5, message_id=20, kind="link", payload={}, site="x")
    await status.failed(no_status, "it's gone")      # the error is sent fresh (id 501)
    clock.now += 61
    await c.sweep()
    assert sorted(api.deleted) == [(5, 10), (5, 11), (5, 20), (5, 501)]


@pytest.mark.anyio
async def test_a_message_can_get_its_own_time(db):
    """The cleanup can keep something longer when asked (nothing uses it right now: everything is 1 minute)."""
    clock, api = Clock(), Api()
    c = Cleaner(db, api, 60, clock)
    with tidying(5, 10, tidy=False) as t:
        note_sent("SendMessage", 5, 11)
        tidy(after=300)
    await finish(c, t)
    clock.now += 61
    await c.sweep()
    assert api.deleted == []
    clock.now += 240
    await c.sweep()
    assert sorted(api.deleted) == [(5, 10), (5, 11)]



def test_chat_replies_vanish_after_the_same_minute_as_everything_else():
    from pathlib import Path
    assert "CHAT_STAYS_S" not in Path("pochi/bot/routes_links.py").read_text(encoding="utf-8")


@pytest.mark.anyio
async def test_passing_boss_notes_vanish_but_plain_ones_stay(db):
    """'The AI is ready' and the like go away after a minute; milestones (admin()) stay."""
    from pochi.bot.status import AdminNotifier
    clock, api = Clock(), Api()
    c = Cleaner(db, api, 60, clock)
    n = AdminNotifier(api, 7, cleaner=c)
    await n.passing("🧠 The AI is ready and on!")    # id 501
    await n.admin("🎉 milestone")                     # id 502
    clock.now += 61
    await c.sweep()
    assert api.deleted == [(7, 501)]



class HtmlApi(Api):
    def __init__(self):
        super().__init__()
        self.html = []

    async def send_text(self, chat_id, text, reply_to=None, html=False):
        (self.html if html else self.sent).append((text, reply_to) if html else text)
        return 500 + len(self.sent) + len(self.html)


@pytest.mark.anyio
async def test_a_failed_link_leaves_a_note_with_the_link_inside_and_the_link_goes(db):
    """🧱 The chat stays a wall of videos: the failed link lives on, tucked in Pochi's note, ready to retry."""
    clock, api = Clock(), HtmlApi()
    c = Cleaner(db, api, 60, clock)
    status = ChatStatusReporter(api, cleaner=c)
    job = Job(id="J1", user_id=1, chat_id=5, message_id=10, kind="link",
              payload={"url": "https://tiktok.com/@a/video/1?x=1&y=<2>"}, site="tiktok", status_message_id=11)
    await status.failed(job, "it's <gone>")
    (text, reply_to), = api.html
    assert reply_to is None                                          # a fresh note: no "deleted message" quote
    assert "it's &lt;gone&gt;" in text and 'href="https://tiktok.com/@a/video/1?x=1&amp;y=&lt;2&gt;"' in text
    assert sorted(api.deleted) == [(5, 10), (5, 11)]                 # the link and the "working on it" message
    clock.now += 3600
    await c.sweep()
    assert sorted(api.deleted) == [(5, 10), (5, 11)]                 # the note stays


@pytest.mark.anyio
async def test_keep_my_link_keeps_it_after_a_failure_too(db):
    api = HtmlApi()

    async def keep_mode(uid):
        return "keep"
    status = ChatStatusReporter(api, cleaner=Cleaner(db, api, 60, Clock()))
    status.link_mode = keep_mode
    job = Job(id="J1", user_id=1, chat_id=5, message_id=10, kind="link", payload={"url": "https://x.com/a/status/1"},
              site="x", status_message_id=11)
    await status.failed(job, "it's gone")
    assert api.html and api.deleted == [(5, 11)]
