"""📜 Subtitles that live inside the video (an MKV can carry dozens): Pochi finds the one in the person's
language and treats it like a separate .srt (burned in or sent as a file)."""
import shutil
import subprocess

import pytest

from helpers import make_ctx
from pochi.engines.runner import SubprocessRunner
from pochi.processors.inner_subs import extract, pick_track
from pochi.storage.db import Database

pytestmark = pytest.mark.anyio


def track(index, lang, title="", codec="subrip", forced=False, default=False):
    return {"index": index, "codec_type": "subtitle", "codec_name": codec,
            "tags": {"language": lang, "title": title}, "disposition": {"forced": int(forced), "default": int(default)}}


def test_spanish_prefers_latin_america():
    streams = [track(2, "eng", "English"), track(3, "spa", "European Spanish"), track(4, "spa", "Latin America Spanish")]
    assert pick_track(streams, "es")["index"] == 4


def test_portuguese_prefers_brazil():
    streams = [track(2, "por", "Portuguese"), track(3, "por", "Brazilian Portuguese")]
    assert pick_track(streams, "pt")["index"] == 3


def test_forced_tracks_are_skipped():
    """A 'forced' track only covers the foreign bits, not the whole movie."""
    streams = [track(2, "eng", "English Forced", forced=True), track(3, "eng", "English SDH")]
    assert pick_track(streams, "en")["index"] == 3
    assert pick_track([track(2, "eng", "Forced")], "en") is None


def test_picture_subtitles_cant_be_used():
    """Blu-ray subtitles are pictures (PGS): they can't become a .srt."""
    assert pick_track([track(2, "eng", codec="hdmv_pgs_subtitle")], "en") is None


def test_none_in_that_language():
    assert pick_track([track(2, "eng"), track(3, "fre")], "es") is None


@pytest.fixture
async def ctx(tmp_path):
    db = await Database.open(tmp_path / "i.db")
    yield make_ctx(tmp_path, db, SubprocessRunner())
    await db.close()


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="needs ffmpeg")
async def test_a_real_mkv_gives_its_spanish_track_as_srt(ctx, tmp_path):
    for lang, text in (("eng", "Hello"), ("spa", "Hola"), ("spa2", "Hola LatAm")):
        (tmp_path / f"{lang}.srt").write_text(f"1\n00:00:00,000 --> 00:00:01,000\n{text}\n", encoding="utf-8")
    mkv = tmp_path / "movie.mkv"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "color=c=black:s=64x64:d=1",
                    "-i", str(tmp_path / "eng.srt"), "-i", str(tmp_path / "spa.srt"), "-i", str(tmp_path / "spa2.srt"),
                    "-map", "0", "-map", "1", "-map", "2", "-map", "3", "-c:v", "libx264", "-c:s", "srt",
                    "-metadata:s:s:0", "language=eng", "-metadata:s:s:1", "language=spa",
                    "-metadata:s:s:1", "title=European Spanish", "-metadata:s:s:2", "language=spa",
                    "-metadata:s:s:2", "title=Latin America Spanish", str(mkv)], check=True)
    out = await extract(ctx, mkv, "es")
    assert out is not None and out.suffix == ".srt" and "Hola LatAm" in out.read_text()
    assert await extract(ctx, mkv, "pt") is None


async def test_a_file_ffprobe_cant_read_is_just_no_subtitles(ctx, tmp_path):
    bad = tmp_path / "x.mkv"
    bad.write_bytes(b"x" * 10)
    assert await extract(ctx, bad, "es") is None
