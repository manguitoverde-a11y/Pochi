"""💬 Subtitles burned into the picture, so they show everywhere (Telegram's player ignores subtitle tracks)."""
import shutil
import subprocess
from pathlib import Path

import pytest

from helpers import make_ctx
from pochi.engines.runner import SubprocessRunner
from pochi.processors import subtitles as S
from pochi.storage.db import Database

needs_ffmpeg = pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg not installed")

SRT = """1
00:00:01,000 --> 00:00:03,500
Hola, ¿qué tal?

2
00:00:04,000 --> 00:00:05,000
Bye
"""


def test_shifting_srt_later_and_earlier():
    later = S.shift(SRT, 2.5, ".srt")
    assert "00:00:03,500 --> 00:00:06,000" in later and "00:00:06,500 --> 00:00:07,500" in later
    earlier = S.shift(SRT, -2, ".srt")
    assert "00:00:00,000 --> 00:00:01,500" in earlier                      # never before 0
    assert S.shift(SRT, 0, ".srt") == SRT


def test_shifting_vtt_and_ass():
    vtt = "WEBVTT\n\n00:01.000 --> 00:02.000\nhi\n\n01:00:01.250 --> 01:00:02.000\nyo\n"
    out = S.shift(vtt, 1, ".vtt")
    assert "00:00:02.000 --> 00:00:03.000" in out and "01:00:02.250 --> 01:00:03.000" in out
    ass = "Dialogue: 0,0:00:01.00,0:00:02.50,Default,,0,0,0,,Hello\n"
    assert S.shift(ass, 0.5, ".ass") == "Dialogue: 0,0:00:01.50,0:00:03.00,Default,,0,0,0,,Hello\n"


def test_old_windows_files_are_read_right(tmp_path):
    p = tmp_path / "es.srt"
    p.write_bytes(SRT.encode("cp1252"))
    assert "¿qué tal?" in S.read_subs(p)
    p.write_bytes(b"\xef\xbb\xbf" + SRT.encode())                            # UTF-8 with a BOM
    assert S.read_subs(p).startswith("1\n")


def test_the_offset_words():
    assert S.parse_offset("") == 0 and S.parse_offset("+2.5") == 2.5 and S.parse_offset("-1") == -1
    assert S.parse_offset("3s") == 3 and S.parse_offset("-0,5") == -0.5
    for bad in ("abc", "+", "5 min", "9999"):
        with pytest.raises(ValueError):
            S.parse_offset(bad)


def test_which_files_are_subtitles():
    assert all(S.is_subtitle(Path(n)) for n in ("a.srt", "b.VTT", "c.ass", "d.ssa"))
    assert not S.is_subtitle(Path("e.txt")) and not S.is_subtitle(Path("f.mkv"))


def test_subtitles_find_their_episode():
    videos = [Path("Show.S01E01.mkv"), Path("Show.S01E02.mkv")]
    subs = [Path("Show.S01E02.en.srt"), Path("Show.S01E01.en.srt"), Path("readme.srt")]
    assert S.match(videos, subs) == {Path("Show.S01E01.mkv"): Path("Show.S01E01.en.srt"),
                                     Path("Show.S01E02.mkv"): Path("Show.S01E02.en.srt")}
    assert S.match([Path("movie.mkv")], [Path("English.srt"), Path("Spanish.srt")]) \
        == {Path("movie.mkv"): Path("English.srt")}                      # one video: the first ticked one


@pytest.fixture
async def ctx(tmp_path):
    db = await Database.open(tmp_path / "p.db")
    c = make_ctx(tmp_path, db, SubprocessRunner())
    c.more_time = lambda s: None
    yield c
    await db.close()


def frame(path: Path, at: float) -> bytes:
    return subprocess.run(["ffmpeg", "-v", "error", "-ss", str(at), "-i", str(path), "-frames:v", "1",
                           "-vf", "scale=160:90", "-f", "rawvideo", "-pix_fmt", "gray", "-"],
                          capture_output=True, check=True).stdout


@needs_ffmpeg
@pytest.mark.anyio
async def test_burning_draws_the_words_onto_the_video(ctx):
    src = ctx.workdir / "in.mkv"
    subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=c=black:size=1280x720:rate=10:duration=6",
                    "-f", "lavfi", "-i", "sine=duration=6", "-c:v", "libx264", "-c:a", "aac", "-shortest",
                    str(src)], check=True)
    subs = ctx.workdir / "English sub's [x].srt"                          # awkward name on purpose
    subs.write_text(SRT)
    seen = []

    async def progress(pct):
        seen.append(pct)
    ctx.progress = progress
    item = await S.burn(ctx, src, subs, offset=0.0)
    assert item.kind == "video" and item.path.suffix == ".mp4"
    assert frame(item.path, 2.0) != frame(src, 2.0)                       # words on screen at 0:02
    info = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                           "stream=codec_name,height", "-of", "csv=p=0", str(item.path)],
                          capture_output=True, text=True).stdout.strip()
    assert info == "h264,720"
    assert seen and max(seen) <= 100


@needs_ffmpeg
@pytest.mark.anyio
async def test_big_videos_come_out_at_720p(ctx):
    src = ctx.workdir / "big.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=c=blue:size=1920x1080:rate=5:duration=2",
                    "-c:v", "libx264", str(src)], check=True)
    subs = ctx.workdir / "s.srt"
    subs.write_text(SRT)
    item = await S.burn(ctx, src, subs)
    h = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=height",
                        "-of", "csv=p=0", str(item.path)], capture_output=True, text=True).stdout.strip()
    assert h == "720"


def test_the_language_is_read_from_the_file_name():
    cases = {"Show.S01E01.en.srt": "en", "Show.S01E01.eng.srt": "en", "English.srt": "en",
             "movie.es.srt": "es", "Movie.Spanish.srt": "es", "movie.spa.srt": "es", "Latino.srt": "es",
             "pelicula.español.srt": "es", "movie.pt-BR.srt": "pt", "movie.por.srt": "pt",
             "Portuguese (Brazil).srt": "pt", "movie.srt": None, "Show.S01E01.srt": None,
             "French.srt": None}
    for name, lang in cases.items():
        assert S.language_of(Path(name)) == lang, name


def test_a_subtitle_as_a_file_next_to_the_video(tmp_path):
    src = tmp_path / "in.srt"
    src.write_bytes(SRT.encode("cp1252"))
    item = S.as_file(src, "John Wick 2014", "es", offset=1.0, outdir=tmp_path)
    assert item.kind == "document" and item.path.name == "John Wick 2014.es.srt"
    text = item.path.read_text(encoding="utf-8")
    assert "¿qué tal?" in text and "00:00:02,000 --> 00:00:04,500" in text   # moved 1 s later, UTF-8 now


def test_the_log_shows_a_bar_and_time_left():
    """pochi-logs while burning: a bar, the percent and roughly how long is left."""
    assert S.burn_line(30, elapsed_s=600) == "Subtitles: burning in [###-------] 30%, about 23 min left"
    assert S.burn_line(5, elapsed_s=30) == "Subtitles: burning in [#---------] 5%, about 10 min left"
    assert S.burn_line(95, elapsed_s=3800) == "Subtitles: burning in [##########] 95%, about 3 min left"
    assert S.burn_line(1, elapsed_s=0) == "Subtitles: burning in [----------] 1%"
    assert all(ord(c) < 128 for c in S.burn_line(50, 100))


def test_a_burn_aims_under_the_size_limit_in_one_go():
    """A 2-hour movie with big files on (2 GB): never more than ~1.95 Mbps of picture, so it fits without
    a second re-make afterwards."""
    args = S.size_cap(7200, 2_000_000_000)
    assert args[0] == "-maxrate" and args[2] == "-bufsize"
    v = int(args[1].rstrip("k"))
    assert 1800 <= v <= 2000 and args[3] == f"{2 * v}k"
    assert (v + 160) * 1000 / 8 * 7200 <= 2_000_000_000                  # picture + sound fit
    assert S.size_cap(None, 2_000_000_000) == [] and S.size_cap(0, 2_000_000_000) == []


def test_short_clips_are_not_held_back():
    assert S.size_cap(60, 2_000_000_000) == []                           # a minute could never reach 2 GB
