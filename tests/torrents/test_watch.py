"""🏴‍☠️ While Seedr works: progress in the chat and in pochi-logs, then the finished torrent joins Pochi's line.
Waiting on Seedr never blocks other links."""
import json
import logging
import re

import pytest

from helpers import Clock
from pochi.torrents import Torrents
from pochi.storage.db import Database

pytestmark = pytest.mark.anyio
MAGNET = "magnet:?xt=urn:btih:" + "a" * 40 + "&dn=Bunny"


class FakeSeedr:
    def __init__(self, add_answer=None):
        self.add_answer = add_answer or {"user_torrent_id": 9, "title": "Bunny", "torrent_hash": "A" * 40}
        self.root = {"torrents": [], "folders": [], "files": []}
        self.deleted, self.added = [], []
        self.linked = True
        self.files = {}

    def connected(self):
        return self.linked

    async def add_magnet(self, magnet):
        self.added.append(magnet)
        return self.add_answer

    async def tasks(self):
        return self.root["torrents"]

    async def root_folders(self):
        return self.root["folders"]

    async def delete(self, kind, item_id):
        self.deleted.append((kind, item_id))

    async def all_files(self, folder_id, depth=2):
        return self.files.get(folder_id, [{"name": "Bunny.mkv", "size": 900_000_000, "folder_file_id": 3}])

    space_left = (100_000_000, 2_000_000_000)

    async def space(self):
        return self.space_left


class FakeApi:
    def __init__(self):
        self.sent, self.edits, self.buttons = [], [], []

    async def send_text(self, chat_id, text, reply_to=None, buttons=None):
        self.sent.append(text)
        return 500 + len(self.sent)

    async def edit_text(self, chat_id, message_id, text, buttons=None):
        self.edits.append((message_id, text))
        self.buttons.append(buttons)


@pytest.fixture
async def setup(tmp_path):
    db = await Database.open(tmp_path / "t.db")
    seedr, api, clock, jobs = FakeSeedr(), FakeApi(), Clock(), []

    async def start_job(entry, folder_id, files):
        jobs.append((entry["name"], folder_id, entry["status"], files))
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
    assert jobs == [("Bunny", 77, 501, [3])]                               # one file: no need to ask
    assert [e["state"] for e in t.pending] == ["sending"]                   # still in line until Seedr is empty
    seedr.root = {"torrents": [], "folders": [], "files": []}
    await t.check_once()
    assert t.pending == []
    shown = [text for _, text in api.edits]
    assert any("40%" in s for s in shown) and any("100%" in s or "done" in s.lower() for s in shown)
    logs = caplog.messages
    added = [m for m in logs if m.startswith("Torrent: added to Seedr")]
    assert len(added) == 1 and re.fullmatch(r"Torrent: added to Seedr \(#[0-9a-f]{6}\)", added[0])
    assert not any("Bunny" in m for m in logs)        # 🔒 the name stays out of the log
    assert [m for m in logs if m.startswith("Torrent: at Seedr")] == [
        "Torrent: at Seedr 0%", "Torrent: at Seedr 10%", "Torrent: at Seedr 40%", "Torrent: at Seedr 100%"]
    assert "Torrent: done at Seedr" in logs and "Torrent: sending 1 file(s), joining the torrent line" in logs
    assert all(m.isascii() for m in logs)


async def test_seedr_refusing_is_said_plainly(setup):
    t, seedr, api, *_ = setup
    seedr.add_answer = {"status_code": 400, "reason_phrase": "not_enough_space_wishlist_full"}
    await t.add(MAGNET, 1, 1, 10)
    assert "space" in api.edits[-1][1] and t.pending == []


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
    assert "magnet" not in json.dumps(again.pending)                            # sent to Seedr: link not kept


async def test_seedr_hiccups_dont_lose_anything(setup):
    t, seedr, api, *_ = setup
    await t.add(MAGNET, 1, 1, 10)

    async def broken():
        raise OSError("timed out")
    seedr.tasks = broken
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
    assert jobs == [("Bunny", 5, 501, [3])]


# --- 📋 choosing what to send ------------------------------------------------------------------------

SEASON = [{"name": "Show/S01E02.mkv", "size": 400_000_000, "folder_file_id": 12},
          {"name": "Show/S01E01.mkv", "size": 400_000_000, "folder_file_id": 11},
          {"name": "Show/subs.srt", "size": 50_000, "folder_file_id": 13},
          {"name": "Show/Extras.zip", "size": 3_000_000_000, "folder_file_id": 14}]


async def finished(t, seedr, files=SEASON):
    await t.add(MAGNET, 1, 1, 10)
    seedr.files[77] = files
    seedr.root = {"torrents": [], "folders": [{"id": 77, "name": "Bunny"}], "files": []}
    await t.check_once()
    return t.pending[0] if t.pending else None


def data_of_picker(api):
    return next(d for buttons in reversed(api.buttons) if buttons for row in buttons for t_, d in row
                if t_.startswith("📥"))


def labels(api):
    return [text for row in api.buttons[-1] for text, _ in row]


def data_of(api, start):
    return next(d for row in api.buttons[-1] for text, d in row if text.startswith(start))


async def test_several_files_ask_what_to_send_with_videos_ticked(setup):
    t, seedr, api, clock, jobs, _ = setup
    entry = await finished(t, seedr)
    assert jobs == [] and entry["state"] == "picking"
    assert "What should I send" in api.edits[-1][1]
    shown = labels(api)
    assert shown[:4] == ["☑️ S01E01.mkv · 400 MB", "☑️ S01E02.mkv · 400 MB", "☐ subs.srt · 50 KB",
                         "🚫 Extras.zip · 3 GB"]
    assert "📥 Send selected (2)" in shown and "🎬 Just the videos" in shown and "🗑 Cancel" in shown
    assert all(len(d.encode()) <= 64 for row in api.buttons[-1] for _, d in row)


async def test_ticking_and_sending_the_chosen_files(setup):
    t, seedr, api, clock, jobs, _ = setup
    await finished(t, seedr)
    assert "subs" in await t.tap(data_of(api, "☐ subs"), 1, False)                     # tick the subtitles
    await t.tap(data_of(api, "☑️ S01E02"), 1, False)                                    # untick episode 2
    assert "📥 Send selected (2)" in labels(api)
    await t.tap(data_of(api, "📥"), 1, False)
    assert jobs == [("Bunny", 77, 501, [11, 13])] and t.pending[0]["state"] == "sending"


async def test_too_big_files_cant_be_ticked(setup):
    t, seedr, api, clock, jobs, _ = setup
    await finished(t, seedr)
    note = await t.tap(data_of(api, "🚫"), 1, False)
    assert "too big" in note.lower() and "📥 Send selected (2)" in labels(api)


async def test_just_the_videos(setup):
    t, seedr, api, clock, jobs, _ = setup
    await finished(t, seedr)
    await t.tap(data_of(api, "☑️ S01E01"), 1, False)
    await t.tap(data_of(api, "🎬"), 1, False)
    assert jobs == [("Bunny", 77, 501, [11, 12])]


async def test_cancel_deletes_it_from_seedr(setup):
    t, seedr, api, clock, jobs, _ = setup
    await finished(t, seedr)
    await t.tap(data_of(api, "🗑"), 1, False)
    assert seedr.deleted == [("folder", 77)] and jobs == [] and t.pending == []
    assert "deleted" in api.edits[-1][1].lower() and api.buttons[-1] is None


async def test_no_answer_in_30_minutes_sends_the_videos(setup):
    t, seedr, api, clock, jobs, _ = setup
    await finished(t, seedr)
    clock.advance(29 * 60)
    await t.check_once()
    assert jobs == []
    clock.advance(2 * 60)
    await t.check_once()
    assert jobs == [("Bunny", 77, 501, [11, 12])]


async def test_nothing_ticked_means_nothing_to_send(setup):
    t, seedr, api, clock, jobs, _ = setup
    await finished(t, seedr)
    await t.tap(data_of(api, "☑️ S01E01"), 1, False)
    await t.tap(data_of(api, "☑️ S01E02"), 1, False)
    note = await t.tap(data_of(api, "📥"), 1, False)
    assert "tick" in note.lower() and jobs == []


async def test_old_buttons_do_nothing(setup):
    t, *_ = setup
    assert await t.tap("tp:s:nope", 1, True) is not None and await t.tap("garbage", 1, True) is not None


async def test_a_torrent_with_nothing_sendable_is_cleaned_up(setup):
    t, seedr, api, clock, jobs, _ = setup
    await finished(t, seedr, files=[{"name": "Huge.mkv", "size": 9_000_000_000, "folder_file_id": 1}])
    assert jobs == [] and t.pending == [] and seedr.deleted == [("folder", 77)]
    assert "too big" in api.edits[-1][1].lower()


async def test_the_choice_survives_a_restart(setup):
    t, seedr, api, clock, jobs, db = setup
    await finished(t, seedr)
    again = Torrents(seedr, db, api, t.start_job, clock=clock)
    await again.load()
    await again.tap(data_of(api, "📥"), 1, False)
    assert jobs == [("Bunny", 77, 501, [11, 12])]



async def test_seedrs_own_finished_and_error_states(setup):
    t, seedr, api, clock, jobs, _ = setup
    await t.add(MAGNET, 1, 1, 10)
    seedr.root["torrents"] = [{"id": 9, "name": "whatever", "state": "finished", "progress": 100,
                               "folder_created_id": 88}]
    await t.check_once()
    assert jobs == [("Bunny", 88, 501, [3])]
    seedr.root = {"torrents": [], "folders": [], "files": []}
    await t.check_once()                                             # its folder is gone: Seedr is empty
    await t.add(MAGNET, 1, 1, 10)
    seedr.root["torrents"] = [{"id": 9, "name": "Bunny", "state": "error", "error_detail": "no peers"}]
    await t.check_once()
    assert t.pending == [] and seedr.deleted == [("torrent", 9)] and "no peers" in api.edits[-1][1]



# --- 👥 torrents for everyone (the boss's switch) ---------------------------------------------------

async def test_the_switch_starts_on_boss_only_and_remembers(setup):
    t, seedr, api, clock, jobs, db = setup
    assert await t.everyone() is False
    assert await t.allowed(7, is_boss=True) and not await t.allowed(7, is_boss=False)
    await t.set_everyone(True)
    assert await Torrents(seedr, db, api, t.start_job, clock=clock).everyone() is True
    assert await t.allowed(7, is_boss=False)


async def test_only_the_owner_or_the_boss_can_pick_files(setup):
    t, seedr, api, clock, jobs, _ = setup
    await t.add(MAGNET, chat_id=7, user_id=7, message_id=10)
    seedr.files[77] = SEASON
    seedr.root = {"torrents": [], "folders": [{"id": 77, "name": "Bunny"}], "files": []}
    await t.check_once()
    send = data_of(api, "📥")
    assert "not yours" in (await t.tap(send, 8, False)).lower() and jobs == []
    await t.tap(send, 7, False)
    assert jobs


async def test_the_picker_explains_subtitles_and_zips_when_there_are_some(setup):
    t, seedr, api, clock, jobs, _ = setup
    await finished(t, seedr)
    assert "burn" in api.edits[-1][1].lower() and "unpacked" in api.edits[-1][1]   # SEASON has Extras.zip



# --- 🏴‍☠️ the torrent line: one at Seedr at a time, the rest wait their turn ----------------------------

M2 = "magnet:?xt=urn:btih:" + "b" * 40 + "&dn=Second"
M3 = "magnet:?xt=urn:btih:" + "c" * 40 + "&dn=Third"


async def test_torrents_wait_in_line_and_go_one_by_one(setup):
    t, seedr, api, clock, jobs, _ = setup
    await t.set_everyone(True)
    await t.add(MAGNET, chat_id=7, user_id=7, message_id=10)
    await t.add(M2, chat_id=8, user_id=8, message_id=11)
    await t.add(M3, chat_id=9, user_id=9, message_id=12)
    assert seedr.added == [MAGNET]
    assert "#1 in the torrent line" in api.sent[1] and "#2 in the torrent line" in api.sent[2]
    seedr.root = {"torrents": [], "folders": [{"id": 77, "name": "Bunny"}], "files": []}
    await t.check_once()                                             # Bunny done, its files coming down
    assert seedr.added == [MAGNET] and jobs                          # Second still waits: one at a time
    seedr.root = {"torrents": [], "folders": [], "files": []}
    await t.check_once()                                             # Bunny gone from Seedr -> Second goes
    assert seedr.added == [MAGNET, M2]
    assert any("#1 in the torrent line" in text for mid, text in api.edits if mid == 503)   # Third moved up


async def test_the_boss_skips_ahead_of_friends(setup):
    t, seedr, api, clock, jobs, _ = setup
    await t.set_everyone(True)
    await t.add(MAGNET, chat_id=7, user_id=7, message_id=10)
    await t.add(M2, chat_id=8, user_id=8, message_id=11)
    await t.add(M3, chat_id=1, user_id=1, message_id=12, is_boss=True)
    waiting = [e["name"] for e in t.pending if e["state"] == "waiting"]
    assert waiting == ["Third", "Second"]


async def test_the_next_one_waits_until_seedr_is_empty(setup):
    t, seedr, api, clock, jobs, _ = setup
    await t.add(MAGNET, 1, 1, 10)                                    # Bunny at Seedr
    seedr.root = {"torrents": [], "folders": [{"id": 77, "name": "Bunny"}], "files": []}
    seedr.files[77] = SEASON
    await t.check_once()                                             # Bunny waits for the boss to pick
    await t.add(M2, 1, 1, 11)
    assert seedr.added == [MAGNET] and "#1 in the torrent line" in api.sent[-1]
    await t.tap(data_of_picker(api), 1, True)                         # Bunny's files start coming down
    await t.check_once()
    assert seedr.added == [MAGNET]                                    # still there: Second keeps waiting
    seedr.root = {"torrents": [], "folders": [], "files": []}
    await t.check_once()
    assert seedr.added == [MAGNET, M2]


async def test_a_sent_torrent_stuck_on_seedr_is_cleared_after_6_hours(setup):
    t, seedr, api, clock, jobs, _ = setup
    await t.add(MAGNET, 1, 1, 10)
    seedr.root = {"torrents": [], "folders": [{"id": 77, "name": "Bunny"}], "files": []}
    await t.check_once()
    clock.advance(6 * 3600 + 1)
    await t.check_once()
    assert ("folder", 77) in seedr.deleted and t.pending == []


async def test_a_friend_can_have_three_waiting(setup):
    t, seedr, api, clock, jobs, _ = setup
    await t.set_everyone(True)
    for i, m in enumerate([MAGNET, M2, M3, "magnet:?xt=urn:btih:" + "d" * 40]):
        await t.add(m, 7, 7, 20 + i)
    assert "3 torrents" in api.sent[-1] and len([e for e in t.pending if e["user"] == 7]) == 3


async def test_a_waiting_torrent_keeps_its_link_until_it_goes(setup):
    t, seedr, api, clock, jobs, db = setup
    await t.add(MAGNET, 1, 1, 10)
    await t.add(M2, 1, 1, 11)
    again = Torrents(seedr, db, api, t.start_job, clock=clock)
    await again.load()
    assert [e.get("magnet") for e in again.pending] == [None, M2]    # only the one still waiting


# --- 🧹 nothing lingers: a torrent that ends badly takes its magnet and messages with it --------------

class Cleaner:
    def __init__(self):
        self.later_calls = []

    async def later(self, chat_id, *ids, after=None):
        self.later_calls.append((chat_id, ids))


async def test_a_refused_torrent_cleans_up_after_itself(setup):
    t, seedr, api, *_ = setup
    t.cleaner = Cleaner()
    seedr.add_answer = {"status_code": 400, "reason_phrase": "something odd"}
    await t.add(MAGNET, chat_id=1, user_id=1, message_id=10)
    assert t.cleaner.later_calls == [(1, (501, 10))]                       # the status and the magnet


async def test_cancel_and_not_connected_clean_up_too(setup):
    t, seedr, api, clock, jobs, _ = setup
    t.cleaner = Cleaner()
    await finished(t, seedr)
    await t.tap(data_of(api, "🗑"), 1, False)
    assert (1, (501, 10)) in t.cleaner.later_calls
    seedr.linked = False
    await t.add(MAGNET, chat_id=1, user_id=1, message_id=20)
    assert (1, (502, 20)) in t.cleaner.later_calls


# --- 💬 subtitles in your language are ticked for you, each with its episode -------------------------

LANG_SEASON = [{"name": "Show/S01E01.mkv", "size": 400_000_000, "folder_file_id": 11},
               {"name": "Show/S01E02.mkv", "size": 400_000_000, "folder_file_id": 12},
               {"name": "Show/Subs/S01E01.en.srt", "size": 50_000, "folder_file_id": 21},
               {"name": "Show/Subs/S01E01.es.srt", "size": 50_000, "folder_file_id": 22},
               {"name": "Show/Subs/S01E02.es.srt", "size": 50_000, "folder_file_id": 23}]


async def test_subtitles_in_your_language_come_ticked(setup):
    t, seedr, api, clock, jobs, _ = setup

    async def spanish(user_id):
        return "es"
    t.lang_for = spanish
    await finished(t, seedr, files=LANG_SEASON)
    shown = labels(api)
    assert "☑️ S01E01.es.srt · 50 KB" in shown and "☑️ S01E02.es.srt · 50 KB" in shown
    assert "☐ S01E01.en.srt · 50 KB" in shown
    assert "Spanish subtitles" in api.edits[-1][1]
    await t.tap(data_of(api, "📥"), 1, False)
    assert jobs[-1][3] == [11, 22, 12, 23] or sorted(jobs[-1][3]) == [11, 12, 22, 23]


async def test_no_subtitles_in_your_language_ticks_none(setup):
    t, seedr, api, clock, jobs, _ = setup

    async def portuguese(user_id):
        return "pt"
    t.lang_for = portuguese
    await finished(t, seedr, files=LANG_SEASON)
    assert not any(label.startswith("☑️") and label.endswith("KB") for label in labels(api))


# --- 📋 picking files BEFORE Seedr downloads (file list from the caches, then so= in the magnet) ----------

PRE = [{"index": 0, "path": "S01E01.mkv", "size": 600_000_000},
       {"index": 1, "path": "S01E02.mkv", "size": 600_000_000},
       {"index": 2, "path": "S01E03.mkv", "size": 600_000_000},
       {"index": 3, "path": "Subs/S01E02.es.srt", "size": 50_000}]


def with_list(t, files):
    async def lister(magnet):
        return files
    t.list_files = lister


async def test_the_list_comes_first_and_only_the_chosen_files_go_to_seedr(setup):
    t, seedr, api, clock, jobs, _ = setup
    with_list(t, PRE)

    async def spanish(user_id):
        return "es"
    t.lang_for = spanish
    await t.add(MAGNET, 1, 1, 10)
    assert seedr.added == [] and t.pending[0]["state"] == "choosing"
    text = api.edits[-1][1]
    assert "before" in text.lower() and "3 videos" not in text
    shown = labels(api)
    assert shown[0].startswith("☑️ S01E01.mkv") and any(label.startswith("📥 Get selected (4") for label in shown)
    await t.tap(data_of(api, "☑️ S01E01.mkv"), 1, False)                  # untick episode 1
    await t.tap(data_of(api, "☑️ S01E03.mkv"), 1, False)                  # untick episode 3
    await t.tap(data_of(api, "📥"), 1, False)
    assert seedr.added == [MAGNET + "&so=1,3"]                              # episode 2 + its subtitles


async def test_after_seedr_the_chosen_files_go_out_without_asking_again(setup):
    t, seedr, api, clock, jobs, _ = setup
    with_list(t, PRE)
    await t.add(MAGNET, 1, 1, 10)
    await t.tap(data_of(api, "☑️ S01E01.mkv"), 1, False)
    await t.tap(data_of(api, "☑️ S01E03.mkv"), 1, False)
    await t.tap(data_of(api, "📥"), 1, False)
    seedr.files[77] = [{"name": "S01E02.mkv", "size": 700_000_000, "folder_file_id": 51}]
    seedr.root = {"torrents": [], "folders": [{"id": 77, "name": "Bunny"}], "files": []}
    await t.check_once()
    assert jobs == [("Bunny", 77, 501, [51])]


async def test_if_seedr_ignores_the_choice_only_the_chosen_ones_are_sent(setup, caplog):
    import logging
    t, seedr, api, clock, jobs, _ = setup
    with_list(t, PRE)
    await t.add(MAGNET, 1, 1, 10)
    await t.tap(data_of(api, "☑️ S01E01.mkv"), 1, False)
    await t.tap(data_of(api, "☑️ S01E03.mkv"), 1, False)
    await t.tap(data_of(api, "📥"), 1, False)
    seedr.files[77] = [{"name": f"S01E0{i}.mkv", "size": 700_000_000, "folder_file_id": 50 + i} for i in (1, 2, 3)]
    seedr.root = {"torrents": [], "folders": [{"id": 77, "name": "Bunny"}], "files": []}
    with caplog.at_level(logging.INFO, logger="pochi.torrents"):
        await t.check_once()
    assert jobs == [("Bunny", 77, 501, [52])]
    assert "Seedr ignored the file choice" in caplog.text


async def test_a_torrent_bigger_than_seedr_is_said_right_away(setup):
    """Seedr always takes the WHOLE torrent, even when fewer files are picked: a 3.1 GB season pack never fits
    a 2 GB Seedr. Say so at once, instead of asking what to pick and then failing."""
    t, seedr, api, clock, jobs, _ = setup
    with_list(t, [{"index": i, "path": f"S01E0{i}.mkv", "size": 1_000_000_000} for i in range(3)]
              + [{"index": 3, "path": "S01E04.mkv", "size": 100_000_000}])
    await t.add(MAGNET, 1, 1, 10)
    text = api.edits[-1][1]
    assert seedr.added == [] and t.pending == [] and not api.buttons[-1]    # no picker, not in line
    assert "3.1 GB" in text and "1.9 GB free" in text and "whole torrent" in text.lower()


async def test_no_answer_in_30_minutes_sends_the_videos(setup):
    t, seedr, api, clock, jobs, _ = setup
    await finished(t, seedr)
    clock.advance(29 * 60)
    await t.check_once()
    assert jobs == []
    clock.advance(2 * 60)
    await t.check_once()
    assert jobs == [("Bunny", 77, 501, [11, 12])]


async def test_nothing_ticked_means_nothing_to_send(setup):
    t, seedr, api, clock, jobs, _ = setup
    await finished(t, seedr)
    await t.tap(data_of(api, "☑️ S01E01"), 1, False)
    await t.tap(data_of(api, "☑️ S01E02"), 1, False)
    note = await t.tap(data_of(api, "📥"), 1, False)
    assert "tick" in note.lower() and jobs == []


async def test_old_buttons_do_nothing(setup):
    t, *_ = setup
    assert await t.tap("tp:s:nope", 1, True) is not None and await t.tap("garbage", 1, True) is not None


async def test_a_torrent_with_nothing_sendable_is_cleaned_up(setup):
    t, seedr, api, clock, jobs, _ = setup
    await finished(t, seedr, files=[{"name": "Huge.mkv", "size": 9_000_000_000, "folder_file_id": 1}])
    assert jobs == [] and t.pending == [] and seedr.deleted == [("folder", 77)]
    assert "too big" in api.edits[-1][1].lower()


async def test_the_choice_survives_a_restart(setup):
    t, seedr, api, clock, jobs, db = setup
    await finished(t, seedr)
    again = Torrents(seedr, db, api, t.start_job, clock=clock)
    await again.load()
    await again.tap(data_of(api, "📥"), 1, False)
    assert jobs == [("Bunny", 77, 501, [11, 12])]



async def test_seedrs_own_finished_and_error_states(setup):
    t, seedr, api, clock, jobs, _ = setup
    await t.add(MAGNET, 1, 1, 10)
    seedr.root["torrents"] = [{"id": 9, "name": "whatever", "state": "finished", "progress": 100,
                               "folder_created_id": 88}]
    await t.check_once()
    assert jobs == [("Bunny", 88, 501, [3])]
    seedr.root = {"torrents": [], "folders": [], "files": []}
    await t.check_once()                                             # its folder is gone: Seedr is empty
    await t.add(MAGNET, 1, 1, 10)
    seedr.root["torrents"] = [{"id": 9, "name": "Bunny", "state": "error", "error_detail": "no peers"}]
    await t.check_once()
    assert t.pending == [] and seedr.deleted == [("torrent", 9)] and "no peers" in api.edits[-1][1]



# --- 👥 torrents for everyone (the boss's switch) ---------------------------------------------------

async def test_the_switch_starts_on_boss_only_and_remembers(setup):
    t, seedr, api, clock, jobs, db = setup
    assert await t.everyone() is False
    assert await t.allowed(7, is_boss=True) and not await t.allowed(7, is_boss=False)
    await t.set_everyone(True)
    assert await Torrents(seedr, db, api, t.start_job, clock=clock).everyone() is True
    assert await t.allowed(7, is_boss=False)


async def test_only_the_owner_or_the_boss_can_pick_files(setup):
    t, seedr, api, clock, jobs, _ = setup
    await t.add(MAGNET, chat_id=7, user_id=7, message_id=10)
    seedr.files[77] = SEASON
    seedr.root = {"torrents": [], "folders": [{"id": 77, "name": "Bunny"}], "files": []}
    await t.check_once()
    send = data_of(api, "📥")
    assert "not yours" in (await t.tap(send, 8, False)).lower() and jobs == []
    await t.tap(send, 7, False)
    assert jobs


async def test_the_picker_explains_subtitles_and_zips_when_there_are_some(setup):
    t, seedr, api, clock, jobs, _ = setup
    await finished(t, seedr)
    assert "burn" in api.edits[-1][1].lower() and "unpacked" in api.edits[-1][1]   # SEASON has Extras.zip



# --- 🏴‍☠️ the torrent line: one at Seedr at a time, the rest wait their turn ----------------------------

M2 = "magnet:?xt=urn:btih:" + "b" * 40 + "&dn=Second"
M3 = "magnet:?xt=urn:btih:" + "c" * 40 + "&dn=Third"


async def test_torrents_wait_in_line_and_go_one_by_one(setup):
    t, seedr, api, clock, jobs, _ = setup
    await t.set_everyone(True)
    await t.add(MAGNET, chat_id=7, user_id=7, message_id=10)
    await t.add(M2, chat_id=8, user_id=8, message_id=11)
    await t.add(M3, chat_id=9, user_id=9, message_id=12)
    assert seedr.added == [MAGNET]
    assert "#1 in the torrent line" in api.sent[1] and "#2 in the torrent line" in api.sent[2]
    seedr.root = {"torrents": [], "folders": [{"id": 77, "name": "Bunny"}], "files": []}
    await t.check_once()                                             # Bunny done, its files coming down
    assert seedr.added == [MAGNET] and jobs                          # Second still waits: one at a time
    seedr.root = {"torrents": [], "folders": [], "files": []}
    await t.check_once()                                             # Bunny gone from Seedr -> Second goes
    assert seedr.added == [MAGNET, M2]
    assert any("#1 in the torrent line" in text for mid, text in api.edits if mid == 503)   # Third moved up


async def test_the_boss_skips_ahead_of_friends(setup):
    t, seedr, api, clock, jobs, _ = setup
    await t.set_everyone(True)
    await t.add(MAGNET, chat_id=7, user_id=7, message_id=10)
    await t.add(M2, chat_id=8, user_id=8, message_id=11)
    await t.add(M3, chat_id=1, user_id=1, message_id=12, is_boss=True)
    waiting = [e["name"] for e in t.pending if e["state"] == "waiting"]
    assert waiting == ["Third", "Second"]


async def test_the_next_one_waits_until_seedr_is_empty(setup):
    t, seedr, api, clock, jobs, _ = setup
    await t.add(MAGNET, 1, 1, 10)                                    # Bunny at Seedr
    seedr.root = {"torrents": [], "folders": [{"id": 77, "name": "Bunny"}], "files": []}
    seedr.files[77] = SEASON
    await t.check_once()                                             # Bunny waits for the boss to pick
    await t.add(M2, 1, 1, 11)
    assert seedr.added == [MAGNET] and "#1 in the torrent line" in api.sent[-1]
    await t.tap(data_of_picker(api), 1, True)                         # Bunny's files start coming down
    await t.check_once()
    assert seedr.added == [MAGNET]                                    # still there: Second keeps waiting
    seedr.root = {"torrents": [], "folders": [], "files": []}
    await t.check_once()
    assert seedr.added == [MAGNET, M2]


async def test_a_sent_torrent_stuck_on_seedr_is_cleared_after_6_hours(setup):
    t, seedr, api, clock, jobs, _ = setup
    await t.add(MAGNET, 1, 1, 10)
    seedr.root = {"torrents": [], "folders": [{"id": 77, "name": "Bunny"}], "files": []}
    await t.check_once()
    clock.advance(6 * 3600 + 1)
    await t.check_once()
    assert ("folder", 77) in seedr.deleted and t.pending == []


async def test_a_friend_can_have_three_waiting(setup):
    t, seedr, api, clock, jobs, _ = setup
    await t.set_everyone(True)
    for i, m in enumerate([MAGNET, M2, M3, "magnet:?xt=urn:btih:" + "d" * 40]):
        await t.add(m, 7, 7, 20 + i)
    assert "3 torrents" in api.sent[-1] and len([e for e in t.pending if e["user"] == 7]) == 3


async def test_a_waiting_torrent_keeps_its_link_until_it_goes(setup):
    t, seedr, api, clock, jobs, db = setup
    await t.add(MAGNET, 1, 1, 10)
    await t.add(M2, 1, 1, 11)
    again = Torrents(seedr, db, api, t.start_job, clock=clock)
    await again.load()
    assert [e.get("magnet") for e in again.pending] == [None, M2]    # only the one still waiting


# --- 🧹 nothing lingers: a torrent that ends badly takes its magnet and messages with it --------------

class Cleaner:
    def __init__(self):
        self.later_calls = []

    async def later(self, chat_id, *ids, after=None):
        self.later_calls.append((chat_id, ids))


async def test_a_refused_torrent_cleans_up_after_itself(setup):
    t, seedr, api, *_ = setup
    t.cleaner = Cleaner()
    seedr.add_answer = {"status_code": 400, "reason_phrase": "something odd"}
    await t.add(MAGNET, chat_id=1, user_id=1, message_id=10)
    assert t.cleaner.later_calls == [(1, (501, 10))]                       # the status and the magnet


async def test_cancel_and_not_connected_clean_up_too(setup):
    t, seedr, api, clock, jobs, _ = setup
    t.cleaner = Cleaner()
    await finished(t, seedr)
    await t.tap(data_of(api, "🗑"), 1, False)
    assert (1, (501, 10)) in t.cleaner.later_calls
    seedr.linked = False
    await t.add(MAGNET, chat_id=1, user_id=1, message_id=20)
    assert (1, (502, 20)) in t.cleaner.later_calls


# --- 💬 subtitles in your language are ticked for you, each with its episode -------------------------

LANG_SEASON = [{"name": "Show/S01E01.mkv", "size": 400_000_000, "folder_file_id": 11},
               {"name": "Show/S01E02.mkv", "size": 400_000_000, "folder_file_id": 12},
               {"name": "Show/Subs/S01E01.en.srt", "size": 50_000, "folder_file_id": 21},
               {"name": "Show/Subs/S01E01.es.srt", "size": 50_000, "folder_file_id": 22},
               {"name": "Show/Subs/S01E02.es.srt", "size": 50_000, "folder_file_id": 23}]


async def test_subtitles_in_your_language_come_ticked(setup):
    t, seedr, api, clock, jobs, _ = setup

    async def spanish(user_id):
        return "es"
    t.lang_for = spanish
    await finished(t, seedr, files=LANG_SEASON)
    shown = labels(api)
    assert "☑️ S01E01.es.srt · 50 KB" in shown and "☑️ S01E02.es.srt · 50 KB" in shown
    assert "☐ S01E01.en.srt · 50 KB" in shown
    assert "Spanish subtitles" in api.edits[-1][1]
    await t.tap(data_of(api, "📥"), 1, False)
    assert jobs[-1][3] == [11, 22, 12, 23] or sorted(jobs[-1][3]) == [11, 12, 22, 23]


async def test_no_subtitles_in_your_language_ticks_none(setup):
    t, seedr, api, clock, jobs, _ = setup

    async def portuguese(user_id):
        return "pt"
    t.lang_for = portuguese
    await finished(t, seedr, files=LANG_SEASON)
    assert not any(label.startswith("☑️") and label.endswith("KB") for label in labels(api))


# --- 📋 picking files BEFORE Seedr downloads (file list from the caches, then so= in the magnet) ----------

PRE = [{"index": 0, "path": "S01E01.mkv", "size": 600_000_000},
       {"index": 1, "path": "S01E02.mkv", "size": 600_000_000},
       {"index": 2, "path": "S01E03.mkv", "size": 600_000_000},
       {"index": 3, "path": "Subs/S01E02.es.srt", "size": 50_000}]


def with_list(t, files):
    async def lister(magnet):
        return files
    t.list_files = lister


async def test_the_list_comes_first_and_only_the_chosen_files_go_to_seedr(setup):
    t, seedr, api, clock, jobs, _ = setup
    with_list(t, PRE)

    async def spanish(user_id):
        return "es"
    t.lang_for = spanish
    await t.add(MAGNET, 1, 1, 10)
    assert seedr.added == [] and t.pending[0]["state"] == "choosing"
    text = api.edits[-1][1]
    assert "before" in text.lower() and "3 videos" not in text
    shown = labels(api)
    assert shown[0].startswith("☑️ S01E01.mkv") and any(label.startswith("📥 Get selected (4") for label in shown)
    await t.tap(data_of(api, "☑️ S01E01.mkv"), 1, False)                  # untick episode 1
    await t.tap(data_of(api, "☑️ S01E03.mkv"), 1, False)                  # untick episode 3
    await t.tap(data_of(api, "📥"), 1, False)
    assert seedr.added == [MAGNET + "&so=1,3"]                              # episode 2 + its subtitles


async def test_after_seedr_the_chosen_files_go_out_without_asking_again(setup):
    t, seedr, api, clock, jobs, _ = setup
    with_list(t, PRE)
    await t.add(MAGNET, 1, 1, 10)
    await t.tap(data_of(api, "☑️ S01E01.mkv"), 1, False)
    await t.tap(data_of(api, "☑️ S01E03.mkv"), 1, False)
    await t.tap(data_of(api, "📥"), 1, False)
    seedr.files[77] = [{"name": "S01E02.mkv", "size": 700_000_000, "folder_file_id": 51}]
    seedr.root = {"torrents": [], "folders": [{"id": 77, "name": "Bunny"}], "files": []}
    await t.check_once()
    assert jobs == [("Bunny", 77, 501, [51])]


async def test_if_seedr_ignores_the_choice_only_the_chosen_ones_are_sent(setup, caplog):
    import logging
    t, seedr, api, clock, jobs, _ = setup
    with_list(t, PRE)
    await t.add(MAGNET, 1, 1, 10)
    await t.tap(data_of(api, "☑️ S01E01.mkv"), 1, False)
    await t.tap(data_of(api, "☑️ S01E03.mkv"), 1, False)
    await t.tap(data_of(api, "📥"), 1, False)
    seedr.files[77] = [{"name": f"S01E0{i}.mkv", "size": 700_000_000, "folder_file_id": 50 + i} for i in (1, 2, 3)]
    seedr.root = {"torrents": [], "folders": [{"id": 77, "name": "Bunny"}], "files": []}
    with caplog.at_level(logging.INFO, logger="pochi.torrents"):
        await t.check_once()
    assert jobs == [("Bunny", 77, 501, [52])]
    assert "Seedr ignored the file choice" in caplog.text


async def test_a_torrent_bigger_than_seedr_is_said_right_away(setup):
    """Seedr always takes the WHOLE torrent, even when fewer files are picked: a 3.1 GB season pack never fits
    a 2 GB Seedr. Say so at once, instead of asking what to pick and then failing."""
    t, seedr, api, clock, jobs, _ = setup
    with_list(t, [{"index": i, "path": f"S01E0{i}.mkv", "size": 1_000_000_000} for i in range(3)]
              + [{"index": 3, "path": "S01E04.mkv", "size": 100_000_000}])
    await t.add(MAGNET, 1, 1, 10)
    text = api.edits[-1][1]
    assert seedr.added == [] and t.pending == [] and not api.buttons[-1]    # no picker, not in line
    assert "3.1 GB" in text and "1.9 GB free" in text and "whole torrent" in text.lower()


async def test_too_much_ticked_is_said_before_downloading(setup):
    t, seedr, api, clock, jobs, _ = setup
    with_list(t, PRE)
    seedr.space_left = (1_000_000_000, 3_000_000_000)                       # 2 GB free: the torrent fits…
    await t.add(MAGNET, 1, 1, 10)
    note = await t.tap(data_of(api, "📥"), 1, False)                       # …the 2 GB ticked doesn't fit 1.5?
    assert note is not None


async def test_no_answer_in_30_minutes_gets_whats_ticked(setup):
    t, seedr, api, clock, jobs, _ = setup
    with_list(t, PRE[:2])
    await t.add(MAGNET, 1, 1, 10)
    clock.advance(31 * 60)
    await t.check_once()
    assert seedr.added == [MAGNET + "&so=0-1"]


async def test_one_file_or_no_list_goes_straight_to_seedr(setup):
    t, seedr, api, clock, jobs, _ = setup
    with_list(t, PRE[:1])
    await t.add(MAGNET, 1, 1, 10)
    assert seedr.added == [MAGNET]
    t2 = Torrents(seedr, t.db, api, t.start_job, clock=clock)
    with_list(t2, None)
    seedr.root = {"torrents": [], "folders": [], "files": []}
    t.pending.clear()
    await t2.add(M2, 1, 1, 11)
    assert seedr.added[-1] == M2


# --- ♻️ the same magnet again: straight from Telegram's copy, Seedr never touched ---------------------

def test_torrent_key_is_the_same_for_the_same_delivery_and_changes_with_the_subtitle_setting():
    from pochi.torrents import torrent_key
    a = torrent_key("A" * 40, ["Show/S01E02.mkv", "Subs/S01E02.es.srt"], "attach", "es")
    assert a == torrent_key("a" * 40, ["S01E02.MKV"], "attach", "es")        # folders, subtitles, case: same
    assert a != torrent_key("a" * 40, ["S01E02.mkv"], "burn", "es")           # burned this time: new
    assert a != torrent_key("a" * 40, ["S01E02.mkv"], "attach", "en")
    assert a != torrent_key("b" * 40, ["S01E02.mkv"], "attach", "es")
    assert a.startswith("torrent:") and "a" * 40 not in a                     # a fingerprint, not the hash


async def test_a_single_file_torrent_already_sent_goes_out_from_the_cache(setup):
    t, seedr, api, clock, jobs, _ = setup
    with_list(t, [{"index": 0, "path": "Bunny.mkv", "size": 900_000_000}])
    asked = []

    async def cached(entry, names):
        asked.append(names)

        async def send():
            sent.append(api.edits[-1][1])   # the chat already says so when the job starts
        return send
    sent = []
    t.cached = cached
    await t.add(MAGNET, 1, 1, 10)
    assert asked == [["Bunny.mkv"]] and seedr.added == [] and t.pending == []
    assert sent and "already" in sent[0]


async def test_chosen_files_already_sent_go_out_from_the_cache(setup):
    t, seedr, api, clock, jobs, _ = setup
    with_list(t, PRE)
    asked = []

    async def cached(entry, names):
        asked.append(names)

        async def send():
            sent.append(api.edits[-1][1])   # the chat already says so when the job starts
        return send
    sent = []
    t.cached = cached
    await t.add(MAGNET, 1, 1, 10)
    await t.tap(data_of(api, "☑️ S01E01.mkv"), 1, False)
    await t.tap(data_of(api, "☑️ S01E03.mkv"), 1, False)
    await t.tap(data_of(api, "📥"), 1, False)
    assert "S01E02.mkv" in asked[-1] and seedr.added == [] and t.pending == []


async def test_not_in_the_cache_means_seedr_as_usual(setup):
    t, seedr, api, clock, jobs, _ = setup
    with_list(t, [{"index": 0, "path": "Bunny.mkv", "size": 900_000_000}])

    async def cached(entry, names):
        return None
    t.cached = cached
    await t.add(MAGNET, 1, 1, 10)
    assert seedr.added == [MAGNET]
