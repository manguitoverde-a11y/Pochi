"""/live, plan B: sites streamlink doesn't know (cam sites...). yt-dlp finds the stream, ffmpeg records it."""
import asyncio
import json
from pathlib import Path

import pytest

from pochi.core.errors import InvalidInput, ToolFailed, Unsupported
from pochi.engines.live_ytdlp import record_live_ytdlp
from pochi.engines.runner import RunResult
from pochi.text import messages as M

pytestmark = pytest.mark.anyio

INFO = {"is_live": True, "uploader": "somebody", "title": "hi :3",
        "formats": [{"url": "https://cdn.example/360.m3u8", "height": 360},
                    {"url": "https://cdn.example/720.m3u8", "height": 720,
                     "http_headers": {"User-Agent": "UA", "Referer": "https://site.example/"}},
                    {"url": "https://cdn.example/1080.m3u8", "height": 1080}]}


class Runner:
    """First call: yt-dlp -J (what's there). Second: ffmpeg recording."""
    def __init__(self, listing, write=True, hang=False):
        self.listing, self.write, self.hang, self.calls = listing, write, hang, []

    async def run(self, argv, *, timeout, stage, cwd=None, on_output=None):
        self.calls.append(argv)
        if argv[0] == "yt-dlp":
            return self.listing
        self.argv, self.timeout = argv, timeout
        if self.write:
            Path(argv[-1]).write_bytes(b"ts data")
        if self.hang:
            await asyncio.sleep(30)
        return RunResult(0, "", "")


def ok(info=INFO):
    return RunResult(0, json.dumps(info), "")


async def test_records_the_720p_stream_for_the_time_asked(tmp_path):
    r = Runner(ok())
    rec = await record_live_ytdlp(r, "https://chaturbate.com/somebody/", tmp_path, 120)
    assert r.calls[0][:2] == ["yt-dlp", "-J"] and r.calls[0][-1] == "https://chaturbate.com/somebody/"
    a = r.argv
    assert a[0] == "ffmpeg" and a[a.index("-i") + 1] == "https://cdn.example/720.m3u8"
    assert a[a.index("-t") + 1] == "120" and a[a.index("-c") + 1] == "copy" and r.timeout > 120
    assert "file" not in a[a.index("-protocol_whitelist") + 1].split(",")   # never reads files on the Pi
    assert "User-Agent: UA" in a[a.index("-headers") + 1]
    assert rec.path.read_bytes() == b"ts data" and (rec.author, rec.title) == ("somebody", "hi :3")


async def test_without_heights_takes_the_best(tmp_path):
    r = Runner(ok({"is_live": True, "formats": [{"url": "https://cdn.example/a"}, {"url": "https://cdn.example/b"}]}))
    await record_live_ytdlp(r, "https://stripchat.com/x", tmp_path, 60)
    assert r.argv[r.argv.index("-i") + 1] == "https://cdn.example/b" and "-headers" not in r.argv


@pytest.mark.parametrize("listing,error,message", [
    (RunResult(1, "", "ERROR: [Chaturbate] x: Room is currently offline"), InvalidInput, M.NOT_LIVE),
    (RunResult(1, "", "ERROR: [Stripchat] x: The model is offline"), InvalidInput, M.NOT_LIVE),
    (RunResult(1, "", "ERROR: Unsupported URL: https://x.example/"), Unsupported, M.UNSUPPORTED),
    (RunResult(1, "", "ERROR: something exploded"), ToolFailed, M.DOWNLOAD_FAILED),
    (ok({"is_live": False, "url": "https://cdn.example/v.mp4"}), InvalidInput, M.NOT_LIVE),
])
async def test_problems_are_found_before_recording(tmp_path, listing, error, message):
    r = Runner(listing)
    with pytest.raises(error) as e:
        await record_live_ytdlp(r, "https://chaturbate.com/x", tmp_path, 60)
    assert e.value.user_message == message and len(r.calls) == 1


async def test_a_stream_on_a_private_address_is_refused(tmp_path):
    async def check(url):
        raise InvalidInput(M.PRIVATE_NETWORK)
    r = Runner(ok())
    with pytest.raises(InvalidInput) as e:
        await record_live_ytdlp(r, "https://chaturbate.com/x", tmp_path, 60, check=check)
    assert e.value.user_message == M.PRIVATE_NETWORK and len(r.calls) == 1


async def test_nothing_recorded_means_not_live(tmp_path):
    with pytest.raises(InvalidInput) as e:
        await record_live_ytdlp(Runner(ok(), write=False), "https://chaturbate.com/x", tmp_path, 60)
    assert e.value.user_message == M.NOT_LIVE


async def test_stop_and_send_keeps_what_was_recorded(tmp_path):
    stop = asyncio.Event()
    r = Runner(ok(), hang=True)
    task = asyncio.ensure_future(record_live_ytdlp(r, "https://chaturbate.com/x", tmp_path, 600, stop=stop))
    await asyncio.sleep(0.05)
    stop.set()
    rec = await asyncio.wait_for(task, 5)
    assert rec.path.read_bytes() == b"ts data"


# --- plan C: the page scan (V1's way): the stream's .m3u8 written in the page itself -----------------------
from pochi.engines.live_ytdlp import record_from_page


class Http:
    def __init__(self, page):
        self.page, self.asked = page, []

    async def get_text(self, url, *, timeout=15, headers=None, max_bytes=None):
        self.asked.append(url)
        return self.page


PAGE = """<html><video src="https://cdn.example/clip.mp4"></video>
<script>var hls = "https:\\/\\/edge.example\\/live\\/room_720p.m3u8?token=abc";</script></html>"""


async def test_page_scan_records_the_m3u8_written_in_the_page(tmp_path):
    r = Runner(None)
    rec = await record_from_page(r, Http(PAGE), "https://cams.example/room", tmp_path, 90)
    a = r.argv
    assert a[a.index("-i") + 1] == "https://edge.example/live/room_720p.m3u8?token=abc"   # never the mp4
    assert "Referer: https://cams.example/room" in a[a.index("-headers") + 1]
    assert a[a.index("-t") + 1] == "90" and rec.path.read_bytes() == b"ts data"


async def test_page_scan_without_a_stream_gives_up(tmp_path):
    r = Runner(None)
    assert await record_from_page(r, Http('<video src="/a.mp4">'), "https://cams.example/x", tmp_path, 60) is None
    assert r.calls == []


async def test_page_scan_checks_the_stream_address(tmp_path):
    async def check(url):
        raise InvalidInput(M.PRIVATE_NETWORK)
    r = Runner(None)
    with pytest.raises(InvalidInput):
        await record_from_page(r, Http(PAGE), "https://cams.example/room", tmp_path, 60, check=check)
    assert r.calls == []
