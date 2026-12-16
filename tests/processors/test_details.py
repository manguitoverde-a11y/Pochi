"""Every video goes out with its length, size and a preview picture, so Telegram never shows 0:00 or a
black box (the big-files server doesn't work these out by itself)."""
import shutil
import subprocess
from pathlib import Path

import pytest

from helpers import make_ctx
from pochi.core.models import MediaItem
from pochi.delivery.video_meta import video_kwargs
from pochi.engines.runner import SubprocessRunner
from pochi.processors.details import THUMB_MAX_BYTES, THUMB_SIDE, add_details
from pochi.storage.db import Database

needs_ffmpeg = pytest.mark.skipif(not shutil.which("ffmpeg") or not shutil.which("ffprobe"),
                                  reason="ffmpeg not installed")


def gen(path: Path, seconds: int, size="640x360", extra=()):
    subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", f"testsrc=size={size}:rate=10:duration={seconds}",
                    "-c:v", "libx264", *extra, str(path)], check=True)
    return path


@pytest.fixture
async def ctx(tmp_path):
    db = await Database.open(tmp_path / "p.db")
    yield make_ctx(tmp_path, db, SubprocessRunner())
    await db.close()


def jpeg_size(path: Path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=width,height", "-of", "csv=p=0",
                          str(path)], capture_output=True, text=True, check=True).stdout.strip()
    w, h = out.split(",")
    return int(w), int(h)


@needs_ffmpeg
@pytest.mark.anyio
async def test_a_video_gets_its_length_size_and_a_preview(ctx):
    item = await add_details(ctx, MediaItem(gen(ctx.workdir / "POCHI1.mp4", 3), "video"))
    assert (item.duration, item.width, item.height) == (3, 640, 360)
    assert item.thumb.exists() and item.thumb.suffix == ".jpg"
    assert item.thumb.stat().st_size <= THUMB_MAX_BYTES == 200_000
    w, h = jpeg_size(item.thumb)
    assert max(w, h) <= THUMB_SIDE == 320 and abs(w / h - 640 / 360) < 0.05
    assert "POCHI1" in item.thumb.name                      # named like the video, nothing about the post


@needs_ffmpeg
@pytest.mark.anyio
async def test_a_turned_phone_video_reports_its_real_shape(ctx):
    flat = gen(ctx.workdir / "flat.mp4", 2)
    turned = ctx.workdir / "turned.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-display_rotation:v:0", "90", "-i", str(flat), "-c", "copy",
                    str(turned)], check=True)
    item = await add_details(ctx, MediaItem(turned, "video"))
    assert (item.width, item.height) == (360, 640)


@pytest.mark.anyio
async def test_photos_and_audio_are_left_alone(ctx):
    for kind in ("photo", "audio", "document"):
        item = MediaItem(ctx.workdir / f"x.{kind}", kind)
        assert await add_details(ctx, item) is item


@needs_ffmpeg
@pytest.mark.anyio
async def test_no_preview_is_fine_the_video_still_goes(ctx):
    bad = ctx.workdir / "broken.mp4"
    bad.write_bytes(b"not a video")
    item = await add_details(ctx, MediaItem(bad, "video"))
    assert item.thumb is None and item.duration is None


def test_send_details_for_telegram(tmp_path):
    thumb = tmp_path / "a.thumb.jpg"
    thumb.write_bytes(b"jpg")
    item = MediaItem(tmp_path / "a.mp4", "video", duration=12, width=720, height=1280, thumb=thumb)
    assert video_kwargs(item) == {"duration": 12, "width": 720, "height": 1280, "thumbnail": thumb,
                                  "supports_streaming": True}
    assert video_kwargs(MediaItem(tmp_path / "b.mp4", "video")) == {"supports_streaming": True}
    assert video_kwargs(MediaItem(tmp_path / "c.jpg", "photo")) == {}


def fast_start(path: Path) -> bool:
    """Fast start: the index ('moov') sits before the video data ('mdat'), so it plays while loading."""
    data, pos, order = path.read_bytes(), 0, []
    while pos + 8 <= len(data):                                # the file's top-level boxes, in order
        size = int.from_bytes(data[pos:pos + 4], "big")
        kind = data[pos + 4:pos + 8]
        if size == 1:
            size = int.from_bytes(data[pos + 8:pos + 16], "big")
        order.append(kind)
        if size < 8:
            break
        pos += size
    return b"moov" in order and b"mdat" in order and order.index(b"moov") < order.index(b"mdat")


@needs_ffmpeg
@pytest.mark.anyio
async def test_every_way_out_is_fast_start(ctx):
    from pochi.processors.convert import convert
    from pochi.processors.telegram_ready import make_telegram_ready
    from pochi.processors.trim import TrimSpec, trim
    slow = ctx.workdir / "slow.mp4"                            # the check itself spots an index at the end
    box = lambda kind, body=b"": (8 + len(body)).to_bytes(4, "big") + kind + body
    slow.write_bytes(box(b"ftyp", b"isom") + box(b"mdat", b"x" * 50) + box(b"moov", b"y" * 20))
    assert not fast_start(slow)
    ready = await make_telegram_ready(ctx, MediaItem(gen(ctx.workdir / "a.mp4", 3), "video"))
    converted = await convert(ctx, gen(ctx.workdir / "b.mkv", 3))
    cut = await trim(ctx, gen(ctx.workdir / "c.mp4", 4), TrimSpec(1, 3, False), 4.0)
    exact = await trim(ctx, gen(ctx.workdir / "d.mp4", 4), TrimSpec(1, 3, True), 4.0)
    for item in (ready, converted, cut, exact):
        assert fast_start(item.path), item.path.name
