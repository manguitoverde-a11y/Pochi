"""/audio: the sound of a video as an MP3 that fits Telegram's 50 MB."""
import pytest

from helpers import make_ctx
from test_processors import gen, needs_ffmpeg
from vid_down.core.errors import InvalidInput
from vid_down.core.models import MediaItem
from vid_down.engines.runner import SubprocessRunner
from vid_down.processors.audio_only import audio_bitrate, extract_audio
from vid_down.processors.probe import probe
from vid_down.storage.db import Database
from vid_down.text import messages as M

MB = 1_000_000


def test_bitrate_is_192k_unless_it_would_not_fit():
    assert audio_bitrate(240, 50 * MB) == 192                   # a song
    assert audio_bitrate(3 * 3600, 50 * MB) == 32               # long podcast: squeezed, still speech-ok
    assert audio_bitrate(None, 50 * MB) == 192                  # unknown length: try the normal quality
    assert audio_bitrate(6 * 3600, 50 * MB) is None             # can't fit even at the lowest quality


@pytest.fixture
async def ctx(tmp_path):
    db = await Database.open(tmp_path / "p.db")
    yield make_ctx(tmp_path, db, SubprocessRunner())
    await db.close()


@needs_ffmpeg
@pytest.mark.anyio
async def test_video_becomes_an_mp3(ctx, tmp_path):
    src = gen(tmp_path / "v.mp4", 3)
    item = await extract_audio(ctx, MediaItem(src, "video"))
    assert item.kind == "audio" and item.path.suffix == ".mp3"
    info = await probe(ctx.runner, item.path, timeout=30)
    assert info.acodec == "mp3" and not info.vcodec and 2.5 < info.duration < 3.5


@needs_ffmpeg
@pytest.mark.anyio
async def test_silent_video_says_so(ctx, tmp_path):
    import subprocess
    src = tmp_path / "silent.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "testsrc=size=160x120:rate=10:duration=2",
                    "-c:v", "libx264", str(src)], check=True)
    with pytest.raises(InvalidInput) as e:
        await extract_audio(ctx, MediaItem(src, "video"))
    assert e.value.user_message == M.NO_AUDIO
