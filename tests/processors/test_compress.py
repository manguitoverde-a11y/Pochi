import json
import shutil
import subprocess
from pathlib import Path

import pytest

from fakes import FakeRunner
from helpers import make_ctx
from vid_down.core.errors import TooLarge
from vid_down.core.models import MediaItem
from vid_down.engines.runner import RunResult, SubprocessRunner
from vid_down.processors.compress import plan_compress
from vid_down.processors.probe import probe
from vid_down.processors.telegram_ready import make_telegram_ready
from vid_down.storage.db import Database

MB = 1024 * 1024


def test_short_video_keeps_1080p():
    p = plan_compress(duration=60, limit_bytes=50 * MB)
    assert p.height == 1080 and p.audio_kbps == 128
    assert (p.video_kbps + p.audio_kbps) * 1000 / 8 * 60 < 50 * MB


def test_short_clip_bitrate_is_capped_like_v1():
    # a 38 s clip doesn't need 10 Mbps: v1 capped 1080p at 3000 kbps, and a smaller file uploads faster
    p = plan_compress(duration=38, limit_bytes=50_000_000)
    assert p.video_kbps == 3000 and p.height == 1080


def test_aims_for_40_mb_like_v1():
    for minutes in (2, 4, 10, 20):
        p = plan_compress(duration=minutes * 60, limit_bytes=50 * MB)
        assert (p.video_kbps + p.audio_kbps) * 1000 / 8 * minutes * 60 <= 40 * MB


def test_very_long_videos_use_the_full_room_instead_of_being_refused():
    p = plan_compress(duration=30 * 60, limit_bytes=50 * MB)     # 40 MB would be unwatchable; 46 MB is not
    assert p.video_kbps >= 150
    assert (p.video_kbps + p.audio_kbps) * 1000 / 8 * 30 * 60 <= 0.92 * 50 * MB


def test_compress_caps_frame_rate_at_30():
    from pathlib import Path
    from vid_down.processors.compress import compress_args
    args = compress_args(Path("in.mp4"), plan_compress(duration=60, limit_bytes=50 * MB))
    assert args[args.index("-fpsmax") + 1] == "30"      # 60 fps becomes 30; 24 or 30 fps stay as they are


def test_size_messages_say_50_mb():
    with pytest.raises(TooLarge) as e:
        plan_compress(duration=3 * 3600, limit_bytes=50_000_000)
    assert e.value.user_message == "still too big even after squishing… it's just too long 😭"


def test_longer_video_scales_down():
    assert plan_compress(duration=10 * 60, limit_bytes=50 * MB).height in (480, 360)
    assert plan_compress(duration=4 * 60, limit_bytes=50 * MB).height == 720


def test_too_long_to_compress_is_refused():
    with pytest.raises(TooLarge) as e:
        plan_compress(duration=3 * 3600, limit_bytes=50 * MB)
    assert e.value.user_message == "still too big even after squishing… it's just too long 😭"


def test_unknown_duration_is_refused():
    with pytest.raises(TooLarge):
        plan_compress(duration=None, limit_bytes=50 * MB)


@pytest.fixture
async def db(tmp_path):
    d = await Database.open(tmp_path / "c.db")
    yield d
    await d.close()


@pytest.mark.anyio
async def test_oversize_video_goes_straight_to_compress(tmp_path, db):
    probe_json = json.dumps({"format": {"duration": "60", "size": str(80 * MB), "format_name": "mov,mp4"},
                             "streams": [{"codec_type": "video", "codec_name": "h264"},
                                         {"codec_type": "audio", "codec_name": "aac"}]})
    seen = []

    class R(FakeRunner):
        async def run(self, argv, *, timeout, stage, cwd=None):
            if argv[0] == "ffprobe":
                return RunResult(0, probe_json, "")
            seen.append((stage, argv))
            Path(argv[-1]).write_bytes(b"x" * 1000)
            return RunResult(0, "", "")
    ctx = make_ctx(tmp_path, db, R())
    src = ctx.workdir / "big.mp4"
    with open(src, "wb") as f:
        f.truncate(80 * MB)
    out = await make_telegram_ready(ctx, MediaItem(src, "video"))
    assert [s for s, _ in seen] == ["compress"] and out.path.stat().st_size == 1000
    argv = seen[0][1]
    assert "libx264" in argv and "-b:v" in argv and ctx.reports == ["compressing"]


needs_ffmpeg = pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg not installed")


@needs_ffmpeg
@pytest.mark.anyio
async def test_real_compress_fits_limit(tmp_path, db):
    ctx = make_ctx(tmp_path, db, SubprocessRunner(), max_upload_bytes=600_000, timeout_reencode_min_s=120)
    src = ctx.workdir / "noisy.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "testsrc2=size=1280x720:rate=24:duration=6",
                    "-f", "lavfi", "-i", "sine=duration=6", "-vf", "noise=alls=60:allf=t", "-c:v", "libx264",
                    "-b:v", "6M", "-c:a", "aac", "-shortest", str(src)], check=True)
    assert src.stat().st_size > 600_000
    out = await make_telegram_ready(ctx, MediaItem(src, "video"))
    info = await probe(ctx.runner, out.path, timeout=30)
    assert out.path.stat().st_size <= 600_000 and info.vcodec == "h264" and info.acodec == "aac"
