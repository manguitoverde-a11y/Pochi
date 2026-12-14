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


def _live_probe(duration):
    return json.dumps({"format": {"duration": str(duration), "size": str(80 * MB), "format_name": "mpegts"},
                       "streams": [{"codec_type": "video", "codec_name": "h264", "pix_fmt": "yuv420p"},
                                   {"codec_type": "audio", "codec_name": "aac", "channels": 2}]})


class SquishRunner(FakeRunner):
    """ffmpeg 'outputs' files of the given sizes, one per attempt (sparse files: instant)."""

    def __init__(self, probe_json, sizes):
        super().__init__()
        self.probe_json, self.sizes, self.kbps = probe_json, list(sizes), []

    async def run(self, argv, *, timeout, stage, cwd=None, on_output=None):
        if argv[0] == "ffprobe":
            return RunResult(0, self.probe_json, "")
        if "-b:v" in argv:
            self.kbps.append(int(argv[argv.index("-b:v") + 1].rstrip("k")))
            size = self.sizes.pop(0) if self.sizes else 99 * MB
        else:
            size = 0
        out = Path(argv[-1])
        with open(out, "wb") as f:
            f.truncate(size or 1)
        return RunResult(0, "", "")


@pytest.mark.anyio
async def test_keeps_squishing_until_it_fits(tmp_path, db):
    r = SquishRunner(_live_probe(150), [70 * MB, 60 * MB, 52 * MB, 30 * MB])
    ctx = make_ctx(tmp_path, db, r)
    src = ctx.workdir / "live.ts"
    with open(src, "wb") as f:
        f.truncate(80 * MB)
    item = await make_telegram_ready(ctx, MediaItem(src, "video"))
    assert item.path.stat().st_size == 30 * MB
    assert len(r.kbps) == 4 and r.kbps == sorted(r.kbps, reverse=True)     # smaller every round
    assert ctx.reports.count("compressing") == 4                          # each round gets its own time


@pytest.mark.anyio
async def test_gives_up_only_after_six_tries_or_at_the_quality_floor(tmp_path, db):
    r = SquishRunner(_live_probe(150), [])                                # never fits
    ctx = make_ctx(tmp_path, db, r)
    src = ctx.workdir / "live.ts"
    with open(src, "wb") as f:
        f.truncate(80 * MB)
    with pytest.raises(TooLarge):
        await make_telegram_ready(ctx, MediaItem(src, "video"))
    assert 2 < len(r.kbps) <= 6 and min(r.kbps) >= 150


@pytest.mark.anyio
async def test_live_recordings_trust_the_recorded_length(tmp_path, db):
    r = SquishRunner(_live_probe(5000), [30 * MB])                        # ads broke the clock: "83 minutes"
    ctx = make_ctx(tmp_path, db, r)
    src = ctx.workdir / "live.ts"
    with open(src, "wb") as f:
        f.truncate(80 * MB)
    await make_telegram_ready(ctx, MediaItem(src, "video"), max_duration=150)
    assert r.kbps[0] >= 1500                                              # planned for 2:30, not 83 minutes


@pytest.mark.anyio
async def test_big_files_send_it_as_is_when_squeezing_fails(tmp_path, db):
    """🚀 Big files: a short video that won't squeeze to 40 MB still goes out (it's under the cap)."""
    ctx = make_ctx(tmp_path, db, SubprocessRunner(), big_files=True, max_upload_bytes=50_000_000,
                   squeeze_to_bytes=20_000, squeeze_under_bytes=50_000_000, squeeze_max_s=60,
                   compress_min_video_kbps=20_000, timeout_reencode_min_s=120)
    src = ctx.workdir / "clip.mkv"
    subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "testsrc2=size=640x360:rate=24:duration=3",
                    "-c:v", "libx264", "-b:v", "2M", str(src)], check=True)
    out = await make_telegram_ready(ctx, MediaItem(src, "video"))
    info = await probe(ctx.runner, out.path, timeout=30)
    assert out.path.exists() and out.path.suffix == ".mp4" and info.vcodec == "h264"
    assert out.path.stat().st_size > 20_000
