import pytest

from pochi.core.models import Job
from pochi.core.queue import JobQueue
from pochi.storage.db import Database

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


# --- /update waits its turn ------------------------------------------------------------------------

async def test_a_paused_queue_hands_out_nothing_but_keeps_the_jobs(q):
    await q.enqueue(job(1))
    q.paused = True
    assert await q.claim_next(always) is None
    assert [j.id for j in await q.waiting()] == ["J1"]
    q.paused = False
    assert (await q.claim_next(always)).id == "J1"


async def test_update_waits_for_the_running_download_then_updates(q):
    from pochi.core.updater import update_when_idle
    await q.enqueue(job(1)); await q.enqueue(job(2))
    running = await q.claim_next(always)                 # J1 is downloading, J2 waits in line
    log = []

    async def sleep(s):
        log.append("wait")
        await q.finish(running.id, ok=True)              # the download finishes while we wait

    async def update():
        log.append(("update", q.paused, [j.id for j in await q.waiting()]))
        return True                                      # restarting: stay paused
    assert await update_when_idle(q, update, sleep=sleep) == "updated"
    assert log == ["wait", ("update", True, ["J2"])]      # nothing new started meanwhile; J2 kept for later
    assert q.paused


async def test_nothing_new_means_back_to_work(q):
    from pochi.core.updater import update_when_idle
    await q.enqueue(job(1))

    async def update():
        return False                                     # already up to date
    assert await update_when_idle(q, update) == "updated"
    assert not q.paused and (await q.claim_next(always)).id == "J1"


async def test_an_update_never_gives_up_it_waits_its_turn(q):
    """/update goes next in line: however long the last download takes (every job has its own time limit),
    nothing new starts and the update runs right after it."""
    from pochi.core.updater import update_when_idle
    await q.enqueue(job(1))
    running = await q.claim_next(always)
    await q.enqueue(job(2))
    ticks, called = {"n": 0}, []

    async def sleep(s):
        ticks["n"] += 1
        if ticks["n"] == 500:   # 500 polls of 60 s: over 8 hours
            await q.finish(running.id, ok=True)

    async def update():
        called.append([j.id for j in await q.waiting()])
        return True
    assert await update_when_idle(q, update, sleep=sleep, poll=60) == "updated"
    assert called == [["J2"]]       # J2 never started: the update went first


async def test_a_slow_job_hours_long_still_doesnt_cancel_the_update(q):
    from pochi.core.updater import update_when_idle
    await q.enqueue(slow(1))
    burning = await q.claim_next(always)
    ticks = {"n": 0}

    async def sleep(s):
        ticks["n"] += 1
        if ticks["n"] == 400:   # 400 polls of 60 s: over 6 hours
            await q.finish(burning.id, ok=True)

    async def update():
        return True
    assert await update_when_idle(q, update, sleep=sleep, poll=60) == "updated"


def slow(n):
    j = job(n)
    j.site = "torrent"
    return j


async def test_a_long_burn_doesnt_freeze_everyone_during_update(q):
    """/update while a 🔥 burn runs (an hour): other links keep flowing, no new slow job starts, and the
    update happens right after the burn (it doesn't give up after 30 min)."""
    from pochi.core.updater import update_when_idle
    await q.enqueue(slow(1))
    burning = await q.claim_next(always)
    await q.enqueue(slow(2)); await q.enqueue(job(3))
    log, ticks = [], {"n": 0}

    async def sleep(s):
        ticks["n"] += 1
        if ticks["n"] == 1:   # meanwhile: a friend's link goes through, the next torrent doesn't start
            got = await q.claim_next(always)
            log.append(("claimed", got.id if got else None, q.paused))
            await q.finish(got.id, ok=True)
        if ticks["n"] == 200:   # 200 polls of 60 s = well past 30 min: the burn ends
            await q.finish(burning.id, ok=True)

    async def update():
        log.append(("update", [j.id for j in await q.waiting()]))
        return True
    assert await update_when_idle(q, update, sleep=sleep, poll=60) == "updated"
    assert log == [("claimed", "J3", False), ("update", ["J2"])]


async def test_slow_jobs_go_again_when_nothing_was_updated(q):
    from pochi.core.updater import update_when_idle
    await q.enqueue(slow(1))

    async def update():
        return False
    await update_when_idle(q, update)
    assert (await q.claim_next(always)).id == "J1"
