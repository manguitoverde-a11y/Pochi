import shutil
import subprocess
from pathlib import Path

import pytest

from fakes import FakeRunner
from helpers import make_ctx
from pochi.core.errors import InvalidInput
from pochi.core.models import MediaItem
from pochi.engines.runner import SubprocessRunner
from pochi.processors.convert import convert
from pochi.processors.probe import ProbeInfo, probe
from pochi.processors.telegram_ready import make_telegram_ready
from pochi.processors.trim import TrimSpec, parse_trim, trim
from pochi.storage.db import Database

from pochi.text import messages as M

USAGE = M.TRIM_USAGE


@pytest.mark.parametrize("text,spec", [
    ("0:10-0:45", TrimSpec(10, 45, False)), ("10 - 45", TrimSpec(10, 45, False)),
    ("1:02:03-1:02:30", TrimSpec(3723, 3750, False)), ("exact 0:10-0:45", TrimSpec(10, 45, True)),
    ("  5-7.5 ", TrimSpec(5, 7.5, False))])
def test_parse_trim_ok(text, spec):
    assert parse_trim(text) == spec


@pytest.mark.parametrize("text,msg", [
    ("abc", USAGE), ("", USAGE), ("0:70-0:80", USAGE),
    ("0:45-0:10", M.TRIM_ORDER),
    ("10-10", M.TRIM_ORDER)])
def test_parse_trim_errors(text, msg):
    with pytest.raises(ValueError) as e:
        parse_trim(text)
    assert str(e.value) == msg


needs_ffmpeg = pytest.mark.skipif(not shutil.which("ffmpeg") or not shutil.which("ffprobe"),
                                  reason="ffmpeg not installed")


def gen(path: Path, seconds: int, vcodec="libx264", acodec="aac"):
    subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", f"testsrc=size=160x120:rate=10:duration={seconds}",
                    "-f", "lavfi", "-i", f"sine=duration={seconds}", "-c:v", vcodec, "-g", "10", "-c:a", acodec,
                    "-shortest", str(path)], check=True)
    return path


@pytest.fixture
async def ctx(tmp_path):
    db = await Database.open(tmp_path / "p.db")
    yield make_ctx(tmp_path, db, SubprocessRunner())
    await db.close()


@needs_ffmpeg
@pytest.mark.anyio
async def test_vp9_becomes_h264(ctx):
    src = gen(ctx.workdir / "in.webm", 3, "libvpx-vp9", "libopus")
    item = await make_telegram_ready(ctx, MediaItem(src, "video"))
    info = await probe(ctx.runner, item.path, timeout=30)
    assert (info.vcodec, info.acodec) == ("h264", "aac") and item.path.suffix == ".mp4"
    assert not src.exists()


@needs_ffmpeg
@pytest.mark.anyio
async def test_h264_is_stream_copied(ctx):
    src = gen(ctx.workdir / "in.mkv", 2)
    item = await make_telegram_ready(ctx, MediaItem(src, "video"))
    assert item.path.name == "in.tg.mp4"
    assert (await probe(ctx.runner, item.path, timeout=30)).vcodec == "h264"


@needs_ffmpeg
@pytest.mark.anyio
async def test_trim_fast_and_exact(ctx):
    src = gen(ctx.workdir / "in.mp4", 5)
    out = await trim(ctx, src, TrimSpec(1, 3, False), duration=5.0)
    d = (await probe(ctx.runner, out.path, timeout=30)).duration
    assert 1.0 <= d <= 3.1
    out2 = await trim(ctx, src, TrimSpec(1, 3, True), duration=5.0)
    d2 = (await probe(ctx.runner, out2.path, timeout=30)).duration
    assert 1.8 <= d2 <= 2.2


@needs_ffmpeg
@pytest.mark.anyio
async def test_trim_past_end(ctx):
    src = gen(ctx.workdir / "in.mp4", 5)
    with pytest.raises(InvalidInput) as e:
        await trim(ctx, src, TrimSpec(10, 20, False), duration=5.0)
    assert e.value.user_message == "the video is only 0:05 long, silly~ 💕"


@needs_ffmpeg
@pytest.mark.anyio
async def test_convert_to_mp4(ctx):
    src = gen(ctx.workdir / "in.webm", 2, "libvpx-vp9", "libopus")
    out = await convert(ctx, src)
    info = await probe(ctx.runner, out.path, timeout=30)
    assert out.path.suffix == ".mp4" and (info.vcodec, info.acodec) == ("h264", "aac") and out.kind == "video"


@pytest.mark.anyio
async def test_reencode_timeout_scales_with_duration(tmp_path):
    db = await Database.open(tmp_path / "t.db")
    import json as _j
    probe_json = _j.dumps({"format": {"duration": "1000", "size": "10", "format_name": "matroska,webm"},
                           "streams": [{"codec_type": "video", "codec_name": "vp9"}]})
    from pochi.engines.runner import RunResult
    seen = {}

    class R(FakeRunner):
        async def run(self, argv, *, timeout, stage, cwd=None):
            if argv[0] == "ffprobe":
                return RunResult(0, probe_json, "")
            seen["timeout"] = timeout
            Path(argv[-1]).write_bytes(b"x")
            return RunResult(0, "", "")
    c = make_ctx(tmp_path, db, R())
    src = c.workdir / "a.webm"; src.write_bytes(b"x")
    await make_telegram_ready(c, MediaItem(src, "video"))
    assert seen["timeout"] == 3000
    await db.close()


@pytest.mark.anyio
async def test_fast_trim_is_the_length_asked_even_with_far_apart_keyframes(ctx):
    """A copy cut can only start on a keyframe. When the nearest one is seconds before the start, the clip
    would come out too long (0:15-0:20 gave 10 s): then Pochi cuts precisely instead."""
    import subprocess
    from pochi.processors.probe import probe
    src = ctx.workdir / "long_gop.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "testsrc2=size=320x240:rate=30:duration=30",
                    "-f", "lavfi", "-i", "sine=duration=30", "-shortest", "-c:v", "libx264", "-g", "300",
                    "-keyint_min", "300", "-sc_threshold", "0", "-c:a", "aac", str(src)], check=True)
    out = await trim(ctx, src, TrimSpec(15, 20, False), duration=30.0)
    info = await probe(ctx.runner, out.path, timeout=30)
    assert abs(info.duration - 5) < 0.4, info.duration
