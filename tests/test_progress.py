import asyncio
import pytest

from fakes import FakeRunner, tool
from vid_down.bot.status import ChatStatusReporter, progress_bar, stage_text
from vid_down.core.models import Job
from vid_down.core.progress import Throttle, parse_ffmpeg_progress, parse_ytdlp_progress
from vid_down.engines import ytdlp
from vid_down.engines.runner import RunResult, SubprocessRunner


@pytest.mark.parametrize("line,pct", [
    ("[download]  42.3% of   10.00MiB at    1.20MiB/s ETA 00:05", 42.3),
    ("[download] 100% of 10.00MiB in 00:00:03", 100.0),
    ("[download] Destination: /x/a.mp4", None), ("random", None)])
def test_parse_ytdlp(line, pct):
    assert parse_ytdlp_progress(line) == pct


def test_parse_ffmpeg_progress():
    assert parse_ffmpeg_progress("out_time_us=15000000", duration=60) == 25.0
    assert parse_ffmpeg_progress("out_time_ms=30000000", duration=60) == 50.0   # ffmpeg's "ms" is really µs
    assert parse_ffmpeg_progress("progress=continue", duration=60) is None
    assert parse_ffmpeg_progress("out_time_us=999000000", duration=60) == 100.0


def test_throttle_waits_and_skips_tiny_changes():
    t = [0.0]
    th = Throttle(interval_s=3, min_step=3, clock=lambda: t[0])
    assert th.ready(1) and not th.ready(2)       # first one goes; then too soon
    t[0] = 4
    assert not th.ready(2.5) and th.ready(10)    # too small a change; then a real one
    t[0] = 5
    assert not th.ready(50)


def test_progress_bar():
    assert progress_bar(0) == "🤍" * 10 + " 0%"
    assert progress_bar(42.3) == "💗" * 4 + "🤍" * 6 + " 42%"
    assert progress_bar(100) == "💗" * 10 + " 100%"


class Api:
    def __init__(self):
        self.edits = []

    async def edit_text(self, chat_id, message_id, text):
        self.edits.append(text)

    async def send_chat_action(self, chat_id, action):
        pass


@pytest.mark.anyio
async def test_status_shows_the_bar_under_the_stage():
    api = Api()
    r = ChatStatusReporter(api, action_interval=100)
    j = Job(id="P", user_id=1, chat_id=1, message_id=9, kind="link", payload={}, site="y", status_message_id=5)
    await r.progress(j, "downloading", 42)
    await r.stop(j)
    assert api.edits == [stage_text("downloading", seed=j.id) + "\n💗💗💗💗🤍🤍🤍🤍🤍🤍 42%"]


@pytest.mark.anyio
async def test_runner_streams_lines_while_running():
    seen = []

    async def on_line(line):
        seen.append(line)
    r = await SubprocessRunner().run(["sh", "-c", "echo a; sleep 0.1; echo b >&2; echo c"], timeout=5, stage="t",
                                     on_output=on_line)
    assert r.stdout.split() == ["a", "c"] and r.stderr.strip() == "b"
    assert sorted(seen) == ["a", "b", "c"]


@pytest.mark.anyio
async def test_ytdlp_reports_percentages(tmp_path):
    got = []

    class R(FakeRunner):
        async def run(self, argv, *, timeout, stage, cwd=None, on_output=None):
            for line in ("[download]  10.0% of 5MiB", "[download]  55.5% of 5MiB", "[download] 100% of 5MiB"):
                await on_output(line)
            out = tmp_path / "a.mp4"
            out.write_text("v")
            return RunResult(0, "", "")

    async def progress(pct):
        got.append(pct)
    await ytdlp.download(R(), "u", tmp_path, timeout=5, on_progress=progress)
    assert got == [10.0, 55.5, 100.0]
