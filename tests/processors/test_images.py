import shutil
import subprocess

import pytest

from helpers import make_ctx
from vid_down.core.errors import ToolFailed
from vid_down.core.models import MediaItem
from vid_down.engines import reddit_api
from vid_down.engines.runner import SubprocessRunner
from vid_down.processors.images import sniff
from vid_down.processors.telegram_ready import make_telegram_ready
from vid_down.storage.db import Database

PNG = b"\x89PNG\r\n\x1a\n" + b"\0" * 20
JPEG = b"\xff\xd8\xff\xe0" + b"\0" * 20
WEBP = b"RIFF\x10\x00\x00\x00WEBPVP8 " + b"\0" * 20
AVIF = b"\x00\x00\x00\x1cftypavif" + b"\0" * 20
HEIC = b"\x00\x00\x00\x18ftypheic" + b"\0" * 20
GIF = b"GIF89a" + b"\0" * 20
HTML = b"<!DOCTYPE html><html><head>" + b" " * 20


@pytest.mark.parametrize("data,kind", [(PNG, "png"), (JPEG, "jpeg"), (WEBP, "webp"), (AVIF, "avif"), (HEIC, "heic"),
                                       (GIF, "gif"), (HTML, "html"), (b"\n\n  <html>", "html"), (b"garbage!", None)])
def test_sniff(tmp_path, data, kind):
    p = tmp_path / "x.jpeg"
    p.write_bytes(data)
    assert sniff(p) == kind


def test_reddit_asks_for_an_image_not_a_page():
    h = reddit_api.IMAGE_HEADERS
    assert "text/html" not in h["Accept"] and h["Accept"].startswith("image/") and h["Sec-Fetch-Dest"] == "image"


@pytest.fixture
async def ctx(tmp_path):
    db = await Database.open(tmp_path / "i.db")
    yield make_ctx(tmp_path, db, SubprocessRunner())
    await db.close()


@pytest.mark.anyio
async def test_web_page_instead_of_image_is_a_clear_error(ctx):
    p = ctx.workdir / "1yea4dm_01.jpeg"
    p.write_bytes(HTML * 100)
    with pytest.raises(ToolFailed) as e:
        await make_telegram_ready(ctx, MediaItem(p, "photo"))
    assert "web page" in e.value.log_detail


@pytest.mark.anyio
async def test_wrong_extension_is_fixed_without_converting(ctx):
    p = ctx.workdir / "a_01.jpeg"
    p.write_bytes(PNG)
    out = await make_telegram_ready(ctx, MediaItem(p, "photo"))
    assert out.path.name == "a_01.png" and out.kind == "photo" and out.path.read_bytes() == PNG


@pytest.mark.anyio
async def test_gif_named_as_photo_becomes_an_animation(ctx):
    p = ctx.workdir / "a.jpg"
    p.write_bytes(GIF)
    out = await make_telegram_ready(ctx, MediaItem(p, "photo"))
    assert out.kind == "animation" and out.path.suffix == ".gif"


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg not installed")
@pytest.mark.anyio
async def test_avif_named_jpeg_is_converted_to_a_real_jpeg(ctx):
    src = ctx.workdir / "1yea4dm_01.jpeg"
    avif = ctx.workdir / "make.avif"
    subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "testsrc=size=320x240", "-frames:v", "1",
                    "-c:v", "libaom-av1", "-still-picture", "1", str(avif)], check=True)
    avif.rename(src)
    assert sniff(src) == "avif"
    out = await make_telegram_ready(ctx, MediaItem(src, "photo"))
    assert out.kind == "photo" and out.path.suffix == ".jpg" and sniff(out.path) == "jpeg"
    assert not src.exists()
