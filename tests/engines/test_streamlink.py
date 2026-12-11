"""/live: record up to 3:30 of a live stream with streamlink."""
from pathlib import Path

import pytest

from vid_down.core.errors import InvalidInput, ToolFailed, Unsupported
from vid_down.engines.runner import RunResult
from vid_down.engines.streamlink import QUALITY, live_argv, record_live
from vid_down.text import messages as M

pytestmark = pytest.mark.anyio


def test_argv_stops_after_the_duration_and_prefers_720p():
    argv = live_argv("streamlink", "https://twitch.tv/x", Path("/w/live.ts"), 210)
    assert argv[0] == "streamlink" and argv[-2:] == ["https://twitch.tv/x", QUALITY]
    assert argv[argv.index("--stream-segmented-duration") + 1] == "210"
    assert argv[argv.index("-o") + 1] == "/w/live.ts" and "--force" in argv
    assert QUALITY.startswith("720p,")


class Runner:
    def __init__(self, result, write=True):
        self.result, self.write, self.argv = result, write, None

    async def run(self, argv, *, timeout, stage, cwd=None, on_output=None):
        self.argv, self.timeout = argv, timeout
        if self.write:
            Path(argv[argv.index("-o") + 1]).write_bytes(b"ts data")
        return self.result


async def test_recording_returns_the_file_and_allows_enough_time(tmp_path):
    r = Runner(RunResult(0, "", ""))
    out = await record_live(r, "https://twitch.tv/x", tmp_path, 210)
    assert out.read_bytes() == b"ts data" and r.timeout > 210


@pytest.mark.parametrize("stderr,error,message", [
    ("error: No playable streams found on this URL: https://twitch.tv/x", InvalidInput, M.NOT_LIVE),
    ("error: No plugin can handle URL: https://example.com", Unsupported, M.UNSUPPORTED),
    ("error: something exploded", ToolFailed, M.DOWNLOAD_FAILED),
])
async def test_failures_say_what_happened(tmp_path, stderr, error, message):
    with pytest.raises(error) as e:
        await record_live(Runner(RunResult(1, "", stderr), write=False), "https://twitch.tv/x", tmp_path, 60)
    assert e.value.user_message == message


async def test_nothing_recorded_means_not_live(tmp_path):
    with pytest.raises(InvalidInput) as e:
        await record_live(Runner(RunResult(0, "", ""), write=False), "https://twitch.tv/x", tmp_path, 60)
    assert e.value.user_message == M.NOT_LIVE


@pytest.mark.parametrize("url,caption", [
    ("https://www.twitch.tv/somebody", "🔴 Twitch live"), ("https://youtube.com/live/abc", "🔴 YouTube live"),
    ("https://kick.com/x", "🔴 Kick live"), ("https://example.org/tv", "🔴 Live")])
def test_caption_names_the_site_without_the_link(url, caption):
    from vid_down.engines.streamlink import live_caption
    assert live_caption(url) == caption
