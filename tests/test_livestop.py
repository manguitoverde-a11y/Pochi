"""⏹ Stop and send / /livestop: end a /live recording early and get what was recorded so far."""
import asyncio
from pathlib import Path

import pytest

from vid_down.core.errors import InvalidInput
from vid_down.core.livestop import LiveStops
from vid_down.engines.runner import RunResult
from vid_down.engines.streamlink import record_live
from vid_down.text import messages as M

pytestmark = pytest.mark.anyio

LISTING = RunResult(0, '{"streams": {"720p60": {}, "best": {}}}', "")


class Recorder:
    """streamlink that records until it's stopped (written=False: stopped before any data arrived)."""

    def __init__(self, written=True):
        self.written = written

    async def run(self, argv, *, timeout, stage, cwd=None, on_output=None):
        if "--json" in argv:
            return LISTING
        if self.written:
            Path(argv[argv.index("-o") + 1]).write_bytes(b"ts data")
        await asyncio.sleep(60)
        return RunResult(0, "", "")


async def test_stopping_sends_what_was_recorded(tmp_path):
    stop = asyncio.Event()
    task = asyncio.create_task(record_live(Recorder(), "https://twitch.tv/x", tmp_path, 120, stop=stop))
    await asyncio.sleep(0.05)
    stop.set()
    rec = await asyncio.wait_for(task, 2)
    assert rec.path.read_bytes() == b"ts data" and 0 < rec.max_seconds < 120


async def test_stopping_before_anything_was_recorded_says_so(tmp_path):
    stop = asyncio.Event()
    task = asyncio.create_task(record_live(Recorder(written=False), "https://twitch.tv/x", tmp_path, 120, stop=stop))
    await asyncio.sleep(0.05)
    stop.set()
    with pytest.raises(InvalidInput) as e:
        await asyncio.wait_for(task, 2)
    assert e.value.user_message in M.pool("STOPPED_EMPTY")


def test_only_the_person_recording_or_the_boss_can_stop_it():
    s = LiveStops()
    ev = s.start("J1", user_id=5)
    assert s.stop("J1", by=6, boss=False) is False and not ev.is_set()     # someone else
    assert s.stop("J1", by=5, boss=False) is True and ev.is_set()
    ev2 = s.start("J2", user_id=5)
    assert s.stop("J2", by=1, boss=True) is True and ev2.is_set()          # the boss can
    assert s.stop("NOPE", by=5, boss=False) is False


def test_livestop_finds_your_recording():
    s = LiveStops()
    mine = s.start("J1", user_id=5)
    theirs = s.start("J2", user_id=6)
    assert s.stop_for(5, boss=False) is True and mine.is_set() and not theirs.is_set()
    s.done("J1")
    assert s.stop_for(5, boss=False) is False                              # nothing left of yours
    assert s.stop_for(1, boss=True) is True and theirs.is_set()            # the boss with none: stops the one running


async def test_the_recording_message_has_the_stop_button():
    from vid_down.bot.status import ChatStatusReporter
    from vid_down.core.models import Job

    class Api:
        edits = []

        async def edit_text(self, chat_id, message_id, text, buttons=None):
            self.edits.append(buttons)

        async def send_chat_action(self, chat_id, action):
            pass
    api = Api()
    r = ChatStatusReporter(api)
    job = Job(id="J1", user_id=5, chat_id=5, message_id=1, kind="live", payload={}, site="live", status_message_id=2)
    await r.stage(job, "recording")
    await r.progress(job, "recording", 40)                                 # progress updates keep it
    await r.stage(job, "processing")                                       # gone once recording ends
    await r.stop(job)
    assert api.edits[0] == api.edits[1] == [[("⏹ Stop and send", "livestop:J1")]] and api.edits[2] is None
