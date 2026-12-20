"""/live: record up to 3:30 of a live stream with streamlink."""
from pathlib import Path

import pytest

from pochi.core.errors import InvalidInput, ToolFailed, Unsupported
from pochi.engines.runner import RunResult
from pochi.engines.streamlink import live_argv, pick_quality, record_live
from pochi.text import messages as M

pytestmark = pytest.mark.anyio


def test_argv_stops_after_the_duration():
    argv = live_argv("streamlink", "https://twitch.tv/x", Path("/w/live.ts"), 210, "480p")
    assert argv[0] == "streamlink" and argv[-2:] == ["https://twitch.tv/x", "480p"]
    assert argv[argv.index("--stream-segmented-duration") + 1] == "210"
    assert argv[argv.index("-o") + 1] == "/w/live.ts" and "--force" in argv


@pytest.mark.parametrize("names,expected", [
    (["160p", "360p", "480p", "720p60", "1080p60", "audio_only", "worst", "best"], "720p60"),
    (["160p", "480p", "720p", "720p60", "1080p60", "best"], "720p"),         # same height: 30 fps is half the size
    (["160p", "360p", "480p", "best"], "480p"),                              # no 720p: best below it
    (["1080p60", "best", "worst"], "1080p60"),                               # only source: take it (squished later)
    (["936p60", "1080p60", "best"], "936p60"),                               # nothing <=720: smallest above
    (["160p", "1080p60", "best"], "1080p60"),                                # 160p is too blurry to be worth it
    (["live", "best", "worst"], "best"),                                     # no heights: let streamlink choose
])
def test_quality_fits_the_stream(names, expected):
    assert pick_quality(names) == expected


STREAMS = RunResult(0, '{"metadata": {"author": "Somebody_TV", "title": "late night chill <3"}, '
                       '"streams": {"480p": {}, "720p60": {}, "best": {}}}', "")


class Runner:
    """First call: streamlink --json (the list of qualities). Second: the recording."""

    def __init__(self, result, write=True, listing=STREAMS):
        self.result, self.write, self.listing, self.calls = result, write, listing, []

    async def run(self, argv, *, timeout, stage, cwd=None, on_output=None):
        self.calls.append(argv)
        if "--json" in argv:
            return self.listing
        self.argv, self.timeout = argv, timeout
        if self.write:
            Path(argv[argv.index("-o") + 1]).write_bytes(b"ts data")
        return self.result


async def test_recording_returns_the_file_and_allows_enough_time(tmp_path):
    r = Runner(RunResult(0, "", ""))
    rec = await record_live(r, "https://twitch.tv/x", tmp_path, 210)
    assert rec.path.read_bytes() == b"ts data" and r.timeout > 210 and r.argv[-1] == "720p60"
    assert (rec.author, rec.title) == ("Somebody_TV", "late night chill <3")


@pytest.mark.parametrize("listing,error,message", [
    (RunResult(1, '{"error": "No playable streams found on this URL: https://twitch.tv/x"}', ""), InvalidInput, M.NOT_LIVE),
    (RunResult(1, '{"error": "No plugin can handle URL: https://example.com"}', ""), Unsupported, M.UNSUPPORTED),
])
async def test_offline_or_unknown_is_found_before_recording(tmp_path, listing, error, message):
    r = Runner(RunResult(0, "", ""), listing=listing)
    with pytest.raises(error) as e:
        await record_live(r, "https://twitch.tv/x", tmp_path, 60)
    assert e.value.user_message == message and len(r.calls) == 1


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


@pytest.mark.parametrize("url,author,title,caption", [
    # the name in the link wins: twitch.tv/woojungx4 is "woojungx4", not the display name 우정우정우정우정
    ("https://www.twitch.tv/woojungx4", "우정우정우정우정", "chill", "🟪 <b>woojungx4</b> • <code>LIVE</code>\n<i>chill</i>"),
    ("https://www.twitch.tv/somebody", "Somebody", "chill", "🟪 <b>somebody</b> • <code>LIVE</code>\n<i>chill</i>"),
    ("https://www.twitch.tv/somebody", None, None, "🟪 <b>somebody</b> • <code>LIVE</code>"),   # name from the link
    ("https://kick.com/streamerx", None, "gg", "🟩 <b>streamerx</b> • <code>LIVE</code>\n<i>gg</i>"),
    ("https://www.tiktok.com/@dancer/live", None, None, "🎵 <b>@dancer</b> • <code>LIVE</code>"),
    ("https://youtube.com/live/abc", "Chill Beats", None, "🔴 <b>Chill Beats</b> • <code>LIVE</code>"),
    ("https://example.org/tv", None, None, "🛸 <code>example.org</code> • <code>LIVE</code>"),
])
def test_live_caption_shows_who_is_streaming(url, author, title, caption):
    from pochi.engines.streamlink import live_caption
    assert live_caption(url, author, title) == caption


def test_live_recordings_last_3_30_normally_and_45_min_with_big_files():
    """50 MB can't hold more than ~3:30 of a stream; with 🚀 Big files (1.8 GB) a live can run 45 minutes."""
    from pochi.bot.parsing import LIVE_BIG_MAX_S, LIVE_MAX_S, live_max_text, parse_live
    assert (LIVE_MAX_S, LIVE_BIG_MAX_S) == (210, 2700)
    assert parse_live("https://twitch.tv/x") == ("https://twitch.tv/x", 210)
    assert parse_live("https://twitch.tv/x", max_s=LIVE_BIG_MAX_S) == ("https://twitch.tv/x", 2700)
    assert parse_live("https://twitch.tv/x 45:00", max_s=LIVE_BIG_MAX_S)[1] == 2700
    assert parse_live("https://twitch.tv/x 50:00", max_s=LIVE_BIG_MAX_S)[1] == 2700      # capped
    assert parse_live("https://twitch.tv/x 10:00")[1] == 210                              # no big files: 3:30
    assert (live_max_text(210), live_max_text(2700)) == ("3:30", "45 min")


def test_the_usage_line_says_the_real_limit():
    from pochi.bot.parsing import LIVE_BIG_MAX_S, parse_live
    from pochi.text import messages as M
    for persona in ("pochi", "normal"):
        with M.speaking(persona):
            with pytest.raises(ValueError) as e:
                parse_live("", max_s=LIVE_BIG_MAX_S)
            assert "45 min" in str(e.value) and "{" not in str(e.value)



TIKTOK = RunResult(0, '{"metadata": {"author": "someone"}, "streams": {"h264_ao": {}, "h265_ld": {}, "h265_sd": {}, '
                      '"h264_hd": {}, "h265_hd": {}, "h265_origin": {}, "worst": {}, "best": {}}}', "")


def test_tiktok_lives_record_the_h264_version():
    # H.265 would have to be slowly converted on the Pi; h264_ao is audio only
    assert pick_quality(["h264_ao", "h265_ld", "h265_sd", "h264_hd", "h265_hd", "h265_origin", "worst", "best"]) == "h264_hd"
    assert pick_quality(["h264_sd", "h265_hd", "best"]) == "h264_sd"


class Continuous(Runner):
    """A TikTok-style stream: one continuous stream, so streamlink never stops by itself."""

    async def run(self, argv, *, timeout, stage, cwd=None, on_output=None):
        if "--json" in argv:
            return self.listing
        self.argv, self.timeout = argv, timeout
        if self.write:
            Path(argv[argv.index("-o") + 1]).write_bytes(b"flv data")
        from pochi.core.errors import TimedOut
        raise TimedOut(stage, minutes=timeout / 60)


async def test_continuous_streams_are_stopped_on_time_and_kept(tmp_path):
    r = Continuous(None, listing=TIKTOK)
    rec = await record_live(r, "https://www.tiktok.com/@someone/live", tmp_path, 120)
    assert rec.path.read_bytes() == b"flv data"            # the recording is kept, not thrown away
    assert r.timeout <= 150                                 # stopped soon after 2:00, not at 4:00
    assert rec.max_seconds == r.timeout                     # how long it can be (for squishing)


async def test_continuous_stream_that_never_started_still_fails(tmp_path):
    from pochi.core.errors import TimedOut
    with pytest.raises(TimedOut):
        await record_live(Continuous(None, write=False, listing=TIKTOK), "https://www.tiktok.com/@x/live", tmp_path, 120)


async def test_chunked_streams_still_stop_by_themselves(tmp_path):
    r = Runner(RunResult(0, "", ""))
    rec = await record_live(r, "https://twitch.tv/x", tmp_path, 120)
    assert rec.max_seconds == 120 and "--stream-segmented-duration" in r.argv
