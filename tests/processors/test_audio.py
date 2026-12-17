import shutil
import subprocess
from pathlib import Path

import pytest

from helpers import make_ctx
from pochi.core.models import MediaItem
from pochi.engines.runner import SubprocessRunner
from pochi.processors.audio import AudioPlan, channel_filter, decide_audio, parse_astats
from pochi.processors.probe import ProbeInfo, probe
from pochi.processors.telegram_ready import make_telegram_ready, video_plan
from pochi.processors.trim import TrimSpec, trim
from pochi.storage.db import Database

ASTATS = """[Parsed_astats_0 @ 0x1] Channel: 1
[Parsed_astats_0 @ 0x1] RMS level dB: -21.073726
[Parsed_astats_0 @ 0x1] Channel: 2
[Parsed_astats_0 @ 0x1] RMS level dB: -inf
"""


def info(acodec="aac", channels=2, abitrate=128_000, vcodec="h264", pix_fmt="yuv420p"):
    return ProbeInfo(vcodec, acodec, 10.0, 640, 360, 1000, "mov,mp4", channels=channels, abitrate=abitrate,
                     pix_fmt=pix_fmt)


def test_parse_astats():
    assert parse_astats(ASTATS) == [pytest.approx(-21.07, abs=0.01), float("-inf")]


@pytest.mark.parametrize("channels,rms,expected", [
    (1, [], "pan=stereo|c0=c0|c1=c0"),                       # mono → both sides
    (2, [-20.0, -21.0], None),                                # real stereo: untouched
    (2, [-20.0, float("-inf")], "pan=stereo|c0=c0|c1=c0"),   # only left has sound
    (2, [-95.0, -18.0], "pan=stereo|c0=c1|c1=c1"),           # only right has sound
    (2, [float("-inf"), float("-inf")], None),                # silent: nothing to fix
    (6, [], None),                                            # 5.1: plain downmix to stereo
])
def test_channel_filter(channels, rms, expected):
    assert channel_filter(channels, rms) == expected


def test_balanced_aac_stereo_128k_is_copied():
    plan = decide_audio(info(), None)
    assert plan.copy and plan.filter is None


@pytest.mark.parametrize("kw,filt,reason", [
    (dict(abitrate=192_000), None, "over 128 kbps"),
    (dict(acodec="opus"), None, "opus"),
    (dict(channels=1), "pan=stereo|c0=c0|c1=c0", "mono"),
    (dict(channels=6), None, "6 channels"),
])
def test_reencode_reasons(kw, filt, reason):
    plan = decide_audio(info(**kw), "pan=stereo|c0=c0|c1=c0" if kw.get("channels") == 1 else None)
    assert not plan.copy and plan.filter == filt and reason in plan.reason


def test_one_sided_stereo_is_reencoded_even_if_aac_128k():
    plan = decide_audio(info(), "pan=stereo|c0=c1|c1=c1")
    assert not plan.copy and "one side" in plan.reason
    assert plan.args() == ["-c:a", "aac", "-b:a", "128k", "-ac", "2", "-af", "pan=stereo|c0=c1|c1=c1"]


def test_no_audio_stream():
    assert decide_audio(info(acodec=None, channels=None), None).copy


def test_video_plan():
    assert video_plan(info()) == "copy"
    assert video_plan(info(pix_fmt="yuvj420p")) == "copy"
    assert video_plan(info(pix_fmt="yuv420p10le")) == "reencode"   # WhatsApp can't play 10-bit
    assert video_plan(info(pix_fmt="yuv444p")) == "reencode"
    assert video_plan(info(vcodec="vp9")) == "reencode"


needs_ffmpeg = pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg not installed")


def gen(path, audio_filter, seconds=3, acodec="aac", channels_layout=None):
    cmd = ["ffmpeg", "-v", "error", "-f", "lavfi", "-i", f"testsrc=size=320x240:rate=10:duration={seconds}",
           "-f", "lavfi", "-i", f"sine=f=440:duration={seconds}"]
    if audio_filter:
        cmd += ["-filter_complex", f"[1:a]{audio_filter}[a]", "-map", "0:v", "-map", "[a]"]
    cmd += ["-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", acodec, "-b:a", "128k", "-shortest", str(path)]
    subprocess.run(cmd, check=True)
    return path


def levels(path):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-v", "info", "-i", str(path), "-map", "0:a:0", "-af",
                        "astats=measure_overall=none:measure_perchannel=RMS_level", "-f", "null", "-"],
                       capture_output=True, text=True)
    return parse_astats(r.stderr)


@pytest.fixture
async def ctx(tmp_path):
    db = await Database.open(tmp_path / "a.db")
    yield make_ctx(tmp_path, db, SubprocessRunner())
    await db.close()


@needs_ffmpeg
@pytest.mark.anyio
async def test_left_only_stereo_comes_out_on_both_sides(ctx):
    src = gen(ctx.workdir / "left.mp4", "pan=stereo|c0=c0|c1=0*c0")
    assert levels(src)[1] == float("-inf")
    out = await make_telegram_ready(ctx, MediaItem(src, "video"))
    left, right = levels(out.path)
    assert left > -40 and right > -40 and abs(left - right) < 1


@needs_ffmpeg
@pytest.mark.anyio
async def test_mono_comes_out_stereo(ctx):
    src = gen(ctx.workdir / "mono.mp4", "aformat=channel_layouts=mono")
    out = await make_telegram_ready(ctx, MediaItem(src, "video"))
    p = await probe(ctx.runner, out.path, timeout=30)
    left, right = levels(out.path)
    assert p.channels == 2 and abs(left - right) < 1


@needs_ffmpeg
@pytest.mark.anyio
async def test_real_stereo_is_kept_distinct(ctx):
    src = gen(ctx.workdir / "st.mp4", "pan=stereo|c0=c0|c1=0.25*c0")   # right is quieter, but present
    before = levels(src)
    out = await make_telegram_ready(ctx, MediaItem(src, "video"))
    after = levels(out.path)
    assert abs((after[0] - after[1]) - (before[0] - before[1])) < 1   # the left/right difference survives


@needs_ffmpeg
@pytest.mark.anyio
async def test_fast_trim_also_fixes_one_sided_audio(ctx):
    src = gen(ctx.workdir / "r.mp4", "pan=stereo|c0=0*c0|c1=c0", seconds=5)
    out = await trim(ctx, src, TrimSpec(1, 3, False), duration=5.0)
    left, right = levels(out.path)
    assert left > -40 and abs(left - right) < 1


def test_torrents_keep_hevc_and_h264_instead_of_rebuilding_every_frame():
    """🏴‍☠️ Only repackaging (seconds): HEVC and H.264 in any bit depth. Old codecs still get re-made."""
    for codec, pix in (("hevc", "yuv420p10le"), ("hevc", "yuv420p"), ("h264", "yuv420p10le"), ("h264", "yuv420p")):
        assert video_plan(info(vcodec=codec, pix_fmt=pix), keep=True) == "copy", (codec, pix)
    for codec in ("mpeg4", "msmpeg4v3", "mpeg2video", "vc1", "wmv3", "vp9", "av1"):
        assert video_plan(info(vcodec=codec), keep=True) == "reencode", codec
    assert video_plan(info(vcodec="hevc", pix_fmt="yuv420p10le")) == "reencode"   # other downloads: as before


@pytest.mark.anyio
async def test_kept_hevc_is_tagged_so_iphones_play_it(tmp_path):
    from helpers import make_ctx
    from pochi.core.models import MediaItem
    from pochi.processors import telegram_ready as R

    class Runner:
        async def run(self, argv, **kw):
            self.argv = argv
            Path(argv[-1]).write_bytes(b"x")
            from pochi.engines.runner import RunResult
            return RunResult(0, "", "")
    ctx = make_ctx(tmp_path, None, Runner())
    ctx.keep_codecs = True
    src = tmp_path / "ep.mkv"
    src.write_bytes(b"v")
    await R.remux_for_telegram(ctx, src, tmp_path / "out.mp4", info(vcodec="hevc", pix_fmt="yuv420p10le", acodec="aac"))
    argv = ctx.runner.argv
    assert argv[argv.index("-c:v") + 1] == "copy" and argv[argv.index("-tag:v") + 1] == "hvc1"
    assert "+faststart" in argv
