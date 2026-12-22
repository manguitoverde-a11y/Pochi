"""🟧 The Reddit line: during a Reddit pause links wait (even hours) instead of failing; afterwards they go one
at a time, spaced out; friends can't flood it (same link twice, or more than 3 waiting)."""
import pytest

from helpers import Clock
from pochi.core.models import Job
from pochi.core.queue import JobQueue
from pochi.guards.reddit import PER_FRIEND, SPACING_S, RedditLine
from pochi.guards.session import SessionState
from pochi.storage.db import Database

pytestmark = pytest.mark.anyio
URL = "https://www.reddit.com/r/aww/comments/1abc/cat/"


@pytest.fixture
async def env(tmp_path):
    db = await Database.open(tmp_path / "r.db")
    clock = Clock()
    yield db, clock, SessionState(db, clock), JobQueue(db, clock)
    await db.close()


def job(n, user=7, url=URL):
    return Job(id=f"R{n:05d}", user_id=user, chat_id=user, message_id=n, kind="link", payload={"url": url},
               site="reddit")


async def test_ready_unless_reddit_is_resting_or_the_last_one_was_too_recent(env):
    db, clock, sessions, queue = env
    line = RedditLine(sessions, db, clock)
    assert await line.is_ready() and await line.wait_s(ahead=0) is None
    await line.started()
    assert not await line.is_ready()
    clock.t += SPACING_S
    assert await line.is_ready()
    until = await sessions.rest("reddit")
    assert not await line.is_ready()
    assert await line.wait_s(ahead=0) == pytest.approx(until - clock.t)
    assert await line.wait_s(ahead=2) == pytest.approx(until - clock.t + 2 * SPACING_S)   # spaced after the pause


async def test_the_same_link_twice_is_not_queued_again(env):
    db, clock, sessions, queue = env
    line = RedditLine(sessions, db, clock)
    await queue.enqueue(job(1))
    assert await line.admit(queue, user_id=7, url=URL + "?utm_source=share", is_boss=False) == "already"
    assert await line.admit(queue, user_id=8, url=URL, is_boss=False) is None          # someone else's is fine


async def test_a_friend_can_have_three_waiting_the_boss_any(env):
    db, clock, sessions, queue = env
    line = RedditLine(sessions, db, clock)
    for n in range(PER_FRIEND):
        await queue.enqueue(job(n, url=f"https://www.reddit.com/r/a/comments/{n}x/"))
    assert await line.admit(queue, user_id=7, url="https://www.reddit.com/r/a/comments/new/", is_boss=False) == "full"
    assert await line.admit(queue, user_id=7, url="https://www.reddit.com/r/a/comments/new/", is_boss=True) is None


def test_friends_see_when_it_arrives_never_the_pause():
    """🟧 The waiting line is a 'saved, arriving around HH:MM' line, never Instagram's 'needs a break' one."""
    import time as _t
    from pochi.text import messages as M
    now = 1_000_000.0
    times = [_t.strftime("%H:%M", _t.localtime(now + 3600 + extra)) for extra in (0, 60)]   # rounded up
    text = M.queue_message(2, 3600, now, site="reddit")
    assert text in [line.format(pos=2, time=at) for line in M.pool("QUEUED_LATER") for at in times]
    for word in ("pause", "break", "nap", "limit", "block"):
        assert all(word not in line.lower() for line in M.pool("QUEUED_LATER"))
