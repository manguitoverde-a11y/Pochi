"""🏴‍☠️ The finished torrent's files come from Seedr to the Pi over HTTPS, then Seedr is cleaned up."""
from pathlib import Path

import pytest

from helpers import make_ctx
from pochi.core.errors import TooLarge
from pochi.engines.runner import SubprocessRunner
from pochi.sources.torrent import Torrent, folder_url
from pochi.storage.db import Database

pytestmark = pytest.mark.anyio


class FakeSeedr:
    def __init__(self, files, folder_name="Bunny"):
        self.files, self.name = files, folder_name
        self.deleted, self.fetched = [], []

    async def folder_name(self, folder_id):
        return self.name

    async def all_files(self, folder_id, depth=2):
        return self.files

    async def file_url(self, fid):
        return f"https://dl.seedr.cc/{fid}"

    async def download(self, url, dest, on_progress=None, total=0):
        self.fetched.append(url)
        Path(dest).write_bytes(b"x" * 10)
        if on_progress:
            await on_progress(50.0)

    async def delete(self, kind, item_id):
        self.deleted.append((kind, item_id))


@pytest.fixture
async def ctx(tmp_path):
    db = await Database.open(tmp_path / "p.db")
    c = make_ctx(tmp_path, db, SubprocessRunner())
    extended = []
    c.more_time = extended.append
    c.extended = extended
    yield c
    await db.close()


def test_only_seedr_folder_links_are_torrents():
    src = Torrent(seedr=None)
    assert src.matches(folder_url(77)) and folder_url(77) == "https://www.seedr.cc/folder/77"
    assert not src.matches("https://www.seedr.cc/") and not src.matches("https://example.com/folder/7")


async def test_the_files_arrive_and_seedr_is_emptied(ctx):
    seedr = FakeSeedr([{"name": "Bunny.mkv", "size": 900_000_000, "folder_file_id": 3},
                       {"name": "Bunny.nfo", "size": 100, "folder_file_id": 4}])
    res = await Torrent(seedr).fetch(folder_url(77), ctx.workdir, ctx)
    assert [i.kind for i in res.items] == ["video"] and res.items[0].path.suffix == ".mkv"
    assert seedr.fetched == ["https://dl.seedr.cc/3"] and seedr.deleted == [("folder", 77)]
    assert "Bunny" in res.caption and res.caption.startswith("🏴‍☠️")
    assert ctx.extended                                     # a big file gets extra time to come over


async def test_too_big_for_telegram_is_said_and_seedr_still_emptied(ctx):
    seedr = FakeSeedr([{"name": "Huge.mkv", "size": 9_000_000_000, "folder_file_id": 3}])
    with pytest.raises(TooLarge):
        await Torrent(seedr).fetch(folder_url(78), ctx.workdir, ctx)
    assert seedr.deleted == [("folder", 78)]


async def test_a_failed_download_still_frees_seedr(ctx):
    seedr = FakeSeedr([{"name": "a.mp4", "size": 10, "folder_file_id": 3}])

    async def broken(*a, **k):
        raise OSError("connection reset")
    seedr.download = broken
    with pytest.raises(OSError):
        await Torrent(seedr).fetch(folder_url(79), ctx.workdir, ctx)
    assert seedr.deleted == [("folder", 79)]


async def test_only_the_chosen_files_come_in_the_chosen_order(ctx):
    seedr = FakeSeedr([{"name": "Show/E1.mkv", "size": 400, "folder_file_id": 11},
                       {"name": "Show/E2.mkv", "size": 400, "folder_file_id": 12},
                       {"name": "Show/cover.pdf", "size": 50, "folder_file_id": 13}])
    ctx.job.payload = {"url": folder_url(80), "files": [11, 13]}
    res = await Torrent(seedr).fetch(folder_url(80), ctx.workdir, ctx)
    assert seedr.fetched == ["https://dl.seedr.cc/11", "https://dl.seedr.cc/13"]
    assert [i.kind for i in res.items] == ["video", "document"]                # a pdf comes as a file
    assert seedr.deleted == [("folder", 80)]


async def test_ticked_subtitles_are_burned_into_their_episode(ctx, monkeypatch):
    import pochi.sources.torrent as T
    from pochi.core.models import MediaItem
    burned = []

    async def fake_burn(c, video, subs, offset=0.0):
        burned.append((video.name, subs.name))
        out = video.with_name(video.stem + ".burned.mp4")
        out.write_bytes(b"v")
        return MediaItem(out, "video")
    monkeypatch.setattr(T, "burn", fake_burn)
    seedr = FakeSeedr([{"name": "Show/S01E01.mkv", "size": 400, "folder_file_id": 11},
                       {"name": "Show/S01E02.mkv", "size": 400, "folder_file_id": 12},
                       {"name": "Show/S01E02.en.srt", "size": 50, "folder_file_id": 22},
                       {"name": "Show/notes.srt", "size": 50, "folder_file_id": 23}])
    ctx.job.payload = {"url": folder_url(81), "files": [11, 12, 22, 23]}
    res = await Torrent(seedr).fetch(folder_url(81), ctx.workdir, ctx)
    assert len(burned) == 1 and burned[0][1].endswith(".srt")             # only episode 2 has its subtitles
    assert [i.kind for i in res.items] == ["video", "video", "document"]     # the unmatched one comes as a file
    assert res.items[1].path.name.endswith(".burned.mp4")


async def test_a_ticked_zip_is_unpacked_and_its_videos_sent(ctx):
    import zipfile
    import io
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("Movie/movie.mp4", b"video")
        z.writestr("Movie/readme.txt", b"hi")
    data = buf.getvalue()

    class ZipSeedr(FakeSeedr):
        async def download(self, url, dest, on_progress=None, total=0):
            self.fetched.append(url)
            Path(dest).write_bytes(data)
    seedr = ZipSeedr([{"name": "Movie.zip", "size": len(data), "folder_file_id": 5}])
    res = await Torrent(seedr).fetch(folder_url(82), ctx.workdir, ctx)
    assert [i.kind for i in res.items] == ["video"] and res.items[0].path.read_bytes() == b"video"
    assert seedr.deleted == [("folder", 82)]


async def test_a_zip_with_no_videos_comes_as_the_file(ctx):
    import zipfile
    import io
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("book.pdf", b"pdf")
    data = buf.getvalue()

    class ZipSeedr(FakeSeedr):
        async def download(self, url, dest, on_progress=None, total=0):
            Path(dest).write_bytes(data)
    res = await Torrent(ZipSeedr([{"name": "Book.zip", "size": len(data), "folder_file_id": 6}])).fetch(
        folder_url(83), ctx.workdir, ctx)
    assert [i.kind for i in res.items] == ["document"] and res.items[0].path.suffix == ".zip"


async def test_subtitles_inside_a_zip_come_as_files_not_burned(ctx, monkeypatch):
    import io
    import zipfile
    import pochi.sources.torrent as T
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("m/movie.mp4", b"video")
        z.writestr("m/movie.srt", b"1\n00:00:01,000 --> 00:00:02,000\nhi\n")
    data = buf.getvalue()

    async def no_burn(*a, **k):
        raise AssertionError("nobody ticked those subtitles")
    monkeypatch.setattr(T, "burn", no_burn)

    class ZipSeedr(FakeSeedr):
        async def download(self, url, dest, on_progress=None, total=0):
            Path(dest).write_bytes(data)
    res = await Torrent(ZipSeedr([{"name": "M.zip", "size": len(data), "folder_file_id": 7}])).fetch(
        folder_url(84), ctx.workdir, ctx)
    assert [i.kind for i in res.items] == ["video", "document"]


async def test_videos_remember_their_fingerprint_for_find_subtitles(ctx):
    data = b"\x01" + b"\0" * 200_000

    class BigSeedr(FakeSeedr):
        async def download(self, url, dest, on_progress=None, total=0):
            Path(dest).write_bytes(data)
    seedr = BigSeedr([{"name": "John.Wick.2014.720p.mkv", "size": len(data), "folder_file_id": 9}])
    await Torrent(seedr).fetch(folder_url(85), ctx.workdir, ctx)
    from pochi.opensubs import movie_hash
    info = ctx.job.payload["find_subs"]
    assert info == [{"hash": movie_hash(ctx.workdir / "part01.mkv"), "name": "John Wick 2014 720p"}]


async def test_attached_style_sends_the_subtitle_file_next_to_its_video(ctx, monkeypatch):
    import pochi.sources.torrent as T

    async def no_burn(*a, **k):
        raise AssertionError("this person wants the file, not burned in")
    monkeypatch.setattr(T, "burn", no_burn)
    seedr = FakeSeedr([{"name": "Show/S01E01.mkv", "size": 400, "folder_file_id": 11},
                       {"name": "Show/S01E01.es.srt", "size": 50, "folder_file_id": 22}])
    ctx.job.payload = {"url": folder_url(86), "files": [11, 22], "sub_style": "attach"}
    res = await Torrent(seedr).fetch(folder_url(86), ctx.workdir, ctx)
    assert [(i.kind, i.path.name) for i in res.items] == [("video", "part01.mkv"), ("document", "S01E01.es.srt")]


async def test_the_caption_says_which_subtitles_came_along(ctx, monkeypatch):
    seedr = FakeSeedr([{"name": "Show/S01E01.mkv", "size": 400, "folder_file_id": 11},
                       {"name": "Show/S01E01.es.srt", "size": 50, "folder_file_id": 22}])
    ctx.job.payload = {"url": folder_url(87), "files": [11, 22], "sub_style": "attach"}
    res = await Torrent(seedr).fetch(folder_url(87), ctx.workdir, ctx)
    assert res.caption.endswith(" · 📜 ES")
    seedr2 = FakeSeedr([{"name": "Show/S01E01.mkv", "size": 400, "folder_file_id": 11}])
    ctx.job.payload = {"url": folder_url(88), "files": [11]}
    assert "📜" not in (await Torrent(seedr2).fetch(folder_url(88), ctx.workdir / "b", ctx)).caption


async def test_subtitles_inside_the_video_count_like_a_file(ctx, monkeypatch):
    """📜 The MKV carries a Spanish track: it comes as a file next to the video, no 💬 button needed."""
    import pochi.sources.torrent as T
    asked = []

    async def fake_extract(c, video, lang, outdir=None):
        asked.append(lang)
        out = video.with_name(video.stem + ".inner.srt")
        out.write_text("1\n00:00:00,000 --> 00:00:01,000\nHola\n", encoding="utf-8")
        return out
    monkeypatch.setattr(T, "extract", fake_extract)
    seedr = FakeSeedr([{"name": "Movie (2024)/Movie.2024.1080p.mkv", "size": 400, "folder_file_id": 11}])
    ctx.job.payload = {"url": folder_url(90), "files": [11], "sub_style": "attach", "sub_lang": "es"}
    res = await Torrent(seedr).fetch(folder_url(90), ctx.workdir, ctx)
    assert asked == ["es"]
    assert [i.kind for i in res.items] == ["video", "document"] and res.items[1].path.name.endswith(".es.srt")
    assert res.caption.endswith(" · 📜 ES")
    assert ctx.job.payload["find_subs"] == [None]                 # already has them: no 💬 button


async def test_inner_subtitles_are_burned_when_that_is_the_style(ctx, monkeypatch):
    import pochi.sources.torrent as T
    from pochi.core.models import MediaItem
    burned = []

    async def fake_extract(c, video, lang, outdir=None):
        out = video.with_name("inner.srt")
        out.write_text("1\n00:00:00,000 --> 00:00:01,000\nHola\n", encoding="utf-8")
        return out

    async def fake_burn(c, video, subs, offset=0.0):
        burned.append(subs.name)
        out = video.with_name(video.stem + ".burned.mp4")
        out.write_bytes(b"v")
        return MediaItem(out, "video")
    monkeypatch.setattr(T, "extract", fake_extract)
    monkeypatch.setattr(T, "burn", fake_burn)
    seedr = FakeSeedr([{"name": "Movie.mkv", "size": 400, "folder_file_id": 11}])
    ctx.job.payload = {"url": folder_url(91), "files": [11], "sub_style": "burn", "sub_lang": "es"}
    res = await Torrent(seedr).fetch(folder_url(91), ctx.workdir, ctx)
    assert burned == ["inner.srt"] and [i.kind for i in res.items] == ["video"]


async def test_a_cached_torrent_that_telegram_forgot_is_gone_and_seedr_is_left_alone(ctx):
    """♻️ Sent from Telegram's copy (no Seedr folder): if that copy was rejected, it's simply gone."""
    from pochi.core.errors import NotFound
    seedr = FakeSeedr([])
    with pytest.raises(NotFound):
        await Torrent(seedr).fetch(folder_url(0), ctx.workdir, ctx)
    assert seedr.deleted == []
