import pytest

from vid_down.core.models import Job
from vid_down.core.queue import JobQueue
from vid_down.storage.db import Database

pytestmark = pytest.mark.anyio


def job(i, site="youtube", user=1):
    return Job(id=f"J{i}", user_id=user, chat_id=user, message_id=i, kind="link",
               payload={"url": f"https://x/{i}"}, site=site)


@pytest.fixture
async def q(tmp_path):
    db = await Database.open(tmp_path / "q.db")
    yield JobQueue(db, clock=lambda: 100.0)
    await db.close()


async def always(_):
    return True


async def test_positions_and_fifo(q):
    assert [await q.enqueue(job(i)) for i in range(3)] == [1, 2, 3]
    j = await q.claim_next(always)
    assert j.id == "J0" and j.status == "running" and j.attempts == 1 and j.payload == {"url": "https://x/0"}
    assert await q.position("J1") == 2   # running job still counts ahead


async def test_skips_not_ready(q):
    await q.enqueue(job(1, "instagram"))
    await q.enqueue(job(2, "youtube"))

    async def no_ig(j):
        return j.site != "instagram"
    assert (await q.claim_next(no_ig)).id == "J2"
    assert await q.position("J1") == 2   # J2 is running ahead of it
    assert await q.claim_next(no_ig) is None


async def test_recover_once_then_fail(q):
    await q.enqueue(job(1))
    await q.claim_next(always)
    r = await q.recover()
    assert r.failed == [] and [j.id for j in r.resumed] == ["J1"]
    await q.claim_next(always)
    r = await q.recover()
    assert [j.id for j in r.failed] == ["J1"] and r.resumed == []
    assert await q.counts() == (0, 0)


async def test_instagram_rests_do_not_count_as_interruptions(q):
    await q.enqueue(job(1))
    for _ in range(3):                      # Instagram asked for a rest three times
        await q.claim_next(always)
        await q.requeue("J1")
    await q.claim_next(always)              # then the power went out once
    r = await q.recover()
    assert r.failed == [] and [j.id for j in r.resumed] == ["J1"]


async def test_finish_removes_from_counts(q):
    await q.enqueue(job(1)); await q.enqueue(job(2))
    j = await q.claim_next(always)
    assert await q.counts() == (1, 1)
    await q.finish(j.id, ok=True)
    assert await q.counts() == (1, 0)
    assert await q.position(j.id) is None


async def test_status_message_and_user_jobs(q):
    await q.enqueue(job(1, user=5)); await q.enqueue(job(2, user=6))
    await q.set_status_message("J1", 77)
    js = await q.jobs_for_user(5)
    assert [(j.id, j.status_message_id) for j in js] == [("J1", 77)]
    assert q.wakeup.is_set()
