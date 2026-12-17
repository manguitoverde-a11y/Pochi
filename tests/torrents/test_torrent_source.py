"""🧲 The finished torrent's files come from Seedr to the Pi over HTTPS, then Seedr is cleaned up."""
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
        self.files, self.folder_name = files, folder_name
        self.deleted, self.fetched = [], []

    async def contents(self, folder_id=0):
        return {"name": self.folder_name, "folders": [], "files": self.files}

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
    assert "Bunny" in res.caption and res.caption.startswith("🧲")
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
                       {"name": "Show/subs.srt", "size": 50, "folder_file_id": 13}])
    ctx.job.payload = {"url": folder_url(80), "files": [11, 13]}
    res = await Torrent(seedr).fetch(folder_url(80), ctx.workdir, ctx)
    assert seedr.fetched == ["https://dl.seedr.cc/11", "https://dl.seedr.cc/13"]
    assert [i.kind for i in res.items] == ["video", "document"]                # subtitles as a file
    assert seedr.deleted == [("folder", 80)]
