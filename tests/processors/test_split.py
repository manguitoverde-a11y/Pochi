"""✂️ A video too big for Telegram (a 45-min live past 1.8 GB) goes out in parts, copied, never re-made."""
import shutil
import subprocess

import pytest

from helpers import make_ctx
from pochi.core.models import MediaItem
from pochi.engines.runner import SubprocessRunner
from pochi.processors.split import split_parts
from pochi.storage.db import Database

pytestmark = pytest.mark.anyio


@pytest.fixture
async def ctx(tmp_path):
    db = await Database.open(tmp_path / "s.db")
    yield make_ctx(tmp_path, db, SubprocessRunner())
    await db.close()


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="needs ffmpeg")
async def test_a_too_big_video_is_cut_into_parts_that_each_fit(ctx, tmp_path):
    src = tmp_path / "live.tg.mp4"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "testsrc=s=320x240:r=25:d=12",
                    "-f", "lavfi", "-i", "sine=d=12", "-c:v", "libx264", "-g", "25", "-c:a", "aac", "-shortest",
                    str(src)], check=True)
    size = src.stat().st_size
    cap = size // 3 + size // 10            # needs 3 or 4 parts
    parts = await split_parts(ctx, MediaItem(src, "video"), cap)
    assert 3 <= len(parts) <= 5
    assert all(p.kind == "video" and p.path.stat().st_size <= cap for p in parts)
    assert [p.path.name for p in parts] == sorted(p.path.name for p in parts)       # in order


async def test_a_video_that_fits_is_left_alone(ctx, tmp_path):
    src = tmp_path / "small.mp4"
    src.write_bytes(b"x" * 100)
    item = MediaItem(src, "video")
    assert await split_parts(ctx, item, 1000) == [item]
