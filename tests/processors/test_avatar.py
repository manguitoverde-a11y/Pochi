"""🖼️ /pfp: Pochi's profile picture from a video (a seamless 10 s boomerang loop) or a photo."""
import json
import subprocess

import pytest

from pochi.engines.runner import SubprocessRunner
from pochi.processors.avatar import CLIP_S, MAX_BYTES, SIZE, make_avatar

pytestmark = pytest.mark.anyio


def probe(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(path)],
                         capture_output=True, text=True, check=True)
    return json.loads(out.stdout)


async def test_a_wide_video_becomes_a_square_boomerang_without_sound(tmp_path):
    src = tmp_path / "in.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "testsrc2=size=1280x720:rate=30:duration=8",
                    "-f", "lavfi", "-i", "sine=duration=8", "-shortest", "-c:v", "libx264", "-c:a", "aac", str(src)],
                   check=True)
    out = await make_avatar(SubprocessRunner(), src, tmp_path, animated=True)
    info = probe(out)
    v = [s for s in info["streams"] if s["codec_type"] == "video"]
    assert len(v) == 1 and not [s for s in info["streams"] if s["codec_type"] == "audio"]
    assert (v[0]["width"], v[0]["height"]) == (SIZE, SIZE) and v[0]["codec_name"] == "h264"
    assert abs(float(info["format"]["duration"]) - 2 * CLIP_S) < 0.3          # 5 s forward + 5 s back
    assert out.stat().st_size <= MAX_BYTES


async def test_the_loop_ends_where_it_starts(tmp_path):
    """Forward then backward: the last frame matches the first, so it loops without a jump."""
    src = tmp_path / "in.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "testsrc2=size=640x640:rate=30:duration=6",
                    "-c:v", "libx264", str(src)], check=True)
    out = await make_avatar(SubprocessRunner(), src, tmp_path, animated=True)
    frames = []
    for at in ("0", str(2 * CLIP_S - 0.05)):
        frames.append(subprocess.run(["ffmpeg", "-v", "error", "-ss", at, "-i", str(out), "-frames:v", "1",
                                      "-vf", "scale=16:16", "-f", "rawvideo", "-pix_fmt", "gray", "-"],
                                     capture_output=True, check=True).stdout)
    diff = sum(abs(a - b) for a, b in zip(*frames)) / len(frames[0])
    assert diff < 12


async def test_a_short_video_still_works(tmp_path):
    src = tmp_path / "in.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "testsrc2=size=480x854:rate=30:duration=2",
                    "-c:v", "libx264", str(src)], check=True)
    out = await make_avatar(SubprocessRunner(), src, tmp_path, animated=True)
    assert abs(float(probe(out)["format"]["duration"]) - 4) < 0.3            # 2 s forward + 2 s back


async def test_a_photo_becomes_a_square_picture(tmp_path):
    src = tmp_path / "in.jpg"
    subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "testsrc2=size=1200x900", "-frames:v", "1",
                    str(src)], check=True)
    out = await make_avatar(SubprocessRunner(), src, tmp_path, animated=False)
    v = probe(out)["streams"][0]
    assert out.suffix == ".jpg" and (v["width"], v["height"]) == (SIZE, SIZE)
