"""🧲 While Seedr works: progress in the chat and in pochi-logs, then the finished torrent joins Pochi's line.
Waiting on Seedr never blocks other links."""
import json
import logging

import pytest

from helpers import Clock
from pochi.torrents import Torrents
from pochi.storage.db import Database

pytestmark = pytest.mark.anyio
MAGNET = "magnet:?xt=urn:btih:" + "a" * 40 + "&dn=Bunny"


class FakeSeedr:
    def __init__(self, add_answer=None):
        self.add_answer = add_answer or {"result": True, "title": "Bunny", "torrent_hash": "A" * 40}
        self.root = {"torrents": [], "folders": [], "files": []}
        self.deleted, self.added = [], []
        self.linked = True

    def connected(self):
        return self.linked

    async def add_magnet(self, magnet):
        self.added.append(magnet)
        return self.add_answer

    async def contents(self, folder_id=0):
        return self.root

    async def delete(self, kind, item_id):
        self.deleted.append((kind, item_id))

    async def space(self):
        return 100_000_000, 2_000_000_000


class FakeApi:
    def __init__(self):
        self.sent, self.edits = [], []

    async def send_text(self, chat_id, text, reply_to=None, buttons=None):
        self.sent.append(text)
        return 500 + len(self.sent)

    async def edit_text(self, chat_id, message_id, text, buttons=None):
        self.edits.append((message_id, text))


@pytest.fixture
async def setup(tmp_path):
    db = await Database.open(tmp_path / "t.db")
    seedr, api, clock, jobs = FakeSeedr(), FakeApi(), Clock(), []

    async def start_job(entry, folder_id):
        jobs.append((entry["name"], folder_id, entry["status"]))
    t = Torrents(seedr, db, api, start_job, clock=clock)
    yield t, seedr, api, clock, jobs, db
    await db.close()


def torrent(pct):
    return {"id": 9, "name": "Bunny", "hash": "a" * 40, "progress": str(pct), "size": 900_000_000}


async def test_progress_then_the_finished_torrent_joins_the_line(setup, caplog):
    t, seedr, api, clock, jobs, _ = setup
    with caplog.at_level(logging.INFO, logger="pochi.torrents"):
        await t.add(MAGNET, chat_id=1, user_id=1, message_id=10)
        assert seedr.added == [MAGNET] and "Bunny" in api.sent[0] and "Seedr" in api.sent[0]
        for pct in (0, 4, 12, 47, 100):
            seedr.root["torrents"] = [torrent(pct)]
            await t.check_once()
        seedr.root = {"torrents": [], "folders": [{"id": 77, "name": "Bunny"}], "files": []}
        await t.check_once()
    assert jobs == [("Bunny", 77, 501)] and t.pending == []
    shown = [text for _, text in api.edits]
    assert any("40%" in s for s in shown) and any("100%" in s or "done" in s.lower() for s in shown)
    logs = caplog.messages
    assert "Torrent: added to Seedr (Bunny)" in logs
    assert [m for m in logs if m.startswith("Torrent: at Seedr")] == [
        "Torrent: at Seedr 0%", "Torrent: at Seedr 10%", "Torrent: at Seedr 40%", "Torrent: at Seedr 100%"]
    assert "Torrent: done at Seedr, joining the line to download it" in logs
    assert all(m.isascii() for m in logs)


async def test_seedr_refusing_is_said_plainly(setup):
    t, seedr, api, *_ = setup
    seedr.add_answer = {"result": "not_enough_space_wishlist_full"}
    await t.add(MAGNET, 1, 1, 10)
    assert "space" in api.sent[-1] and t.pending == []


async def test_not_connected_points_to_seedr_command(setup):
    t, seedr, api, *_ = setup
    seedr.linked = False
    await t.add(MAGNET, 1, 1, 10)
    assert "/seedr" in api.sent[-1] and seedr.added == []


async def test_a_stuck_torrent_is_removed_after_3_hours(setup):
    t, seedr, api, clock, jobs, _ = setup
    await t.add(MAGNET, 1, 1, 10)
    seedr.root["torrents"] = [torrent(20)]
    await t.check_once()
    clock.advance(3 * 3600 + 1)
    await t.check_once()
    assert seedr.deleted == [("torrent", 9)] and t.pending == [] and jobs == []
    assert "stuck" in api.edits[-1][1].lower()


async def test_one_that_vanishes_from_seedr_is_reported(setup):
    t, seedr, api, clock, jobs, _ = setup
    await t.add(MAGNET, 1, 1, 10)
    for _ in range(3):
        await t.check_once()                                                    # never shows up
    assert t.pending == [] and "Seedr" in api.edits[-1][1]


async def test_waiting_torrents_survive_a_restart(setup):
    t, seedr, api, clock, jobs, db = setup
    await t.add(MAGNET, 1, 1, 10)
    again = Torrents(seedr, db, api, t.start_job, clock=clock)
    await again.load()
    assert [e["name"] for e in again.pending] == ["Bunny"]
    assert "magnet" not in json.dumps(again.pending)                            # no links kept


async def test_seedr_hiccups_dont_lose_anything(setup):
    t, seedr, api, *_ = setup
    await t.add(MAGNET, 1, 1, 10)

    async def broken(folder_id=0):
        raise OSError("timed out")
    seedr.contents = broken
    await t.check_once()
    assert len(t.pending) == 1


async def test_the_loop_wakes_up_when_a_magnet_arrives(setup):
    import asyncio
    t, seedr, api, clock, jobs, _ = setup
    t.poll_s = 0.05
    stop = asyncio.Event()
    task = asyncio.create_task(t.loop(stop))
    await asyncio.sleep(0.05)                                   # nothing waiting: it sleeps long
    await t.add(MAGNET, 1, 1, 10)
    seedr.root = {"torrents": [], "folders": [{"id": 5, "name": "Bunny"}], "files": []}
    for _ in range(40):
        await asyncio.sleep(0.05)
        if jobs:
            break
    stop.set()
    await asyncio.wait_for(task, 2)
    assert jobs == [("Bunny", 5, 501)]
