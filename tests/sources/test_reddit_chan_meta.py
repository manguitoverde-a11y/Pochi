import json
from pathlib import Path

import pytest

from fakes import FakeRunner
from helpers import make_ctx
from vid_down.engines.common import EngineOutput
from vid_down.sources import chan as chan_mod
from vid_down.sources.chan import Chan, candidate_threads, find_post, thread_title
from vid_down.sources.reddit import Reddit, subreddit_of
from vid_down.storage.db import Database

URL = "https://www.reddit.com/r/WeirdThingsToLearn/comments/1y2tx18/the_father_saw/"


@pytest.mark.parametrize("info,url,expected", [
    ({"subreddit": "pics"}, URL, "pics"),
    ({"subreddit_name": "aww"}, URL, "aww"),
    ({"channel_id": "videos"}, URL, "videos"),
    ({"playlist_title": "Cool stuff (r/interestingasfuck)"}, URL, "interestingasfuck"),
    ({"webpage_url": "https://www.reddit.com/r/Damnthatsinteresting/comments/a/b/"}, "https://v.redd.it/x",
     "Damnthatsinteresting"),
    ({}, URL, "WeirdThingsToLearn"),
    ({}, "https://v.redd.it/abc", None),
])
def test_subreddit_fallback_chain_like_v1(info, url, expected):
    assert subreddit_of(info, url) == expected


def test_reddit_caption_uses_the_link_when_tools_dont_say():
    out = EngineOutput([Path("a.mp4")], [{"title": "The father saw"}])
    assert Reddit().caption_for(out, URL) == "`🟧 Reddit | WeirdThingsToLearn`\n`✉ The father saw`"


CATALOG = [{"page": 1, "threads": [
    {"no": 1, "time": 1_700_000_000, "last_modified": 1_700_000_100, "sub": "Too early"},
    {"no": 2, "time": 1_700_000_500, "last_modified": 1_700_009_000, "sub": "Webm thread",
     "last_replies": []},
    {"no": 3, "time": 1_700_005_000, "last_modified": 1_700_009_000},
]}]
THREAD2 = {"posts": [{"no": 2, "sub": "Webm thread", "tim": 1_700_000_500_123},
                     {"no": 9, "tim": 1_700_001_000_000, "filename": "funny cat", "ext": ".webm"}]}


def test_candidates_are_threads_alive_at_upload_time():
    assert [t["no"] for t in candidate_threads(CATALOG, 1_700_001_000_000)] == [2]


def test_find_post_and_title():
    post = find_post(THREAD2, 1_700_001_000_000)
    assert post["filename"] == "funny cat"
    assert thread_title(THREAD2) == "Webm thread"
    assert thread_title({"posts": [{"com": "<b>Post</b> your<br>best &amp; worst"}]}) == "Post your best & worst"


def test_find_in_catalog_last_replies_without_fetching_thread():
    catalog = [{"threads": [{"no": 5, "time": 1, "last_modified": 2, "sub": "Hit",
                             "last_replies": [{"tim": 1_234, "filename": "x", "ext": ".mp4"}]}]}]
    assert [t["no"] for t in candidate_threads(catalog, 1_234)] == [5]


class Api:
    def __init__(self, pages):
        self.pages, self.calls = pages, []

    async def get_json(self, url, *, timeout, headers=None):
        self.calls.append(url)
        if url not in self.pages:
            raise OSError("404")
        return self.pages[url]

    async def download(self, url, dest, *, timeout, max_bytes, headers=None):
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(b"x")
        return dest


@pytest.fixture
async def db(tmp_path):
    d = await Database.open(tmp_path / "c.db")
    yield d
    await d.close()


@pytest.mark.anyio
async def test_chan_caption_like_v1_with_original_name_and_thread(tmp_path, db, monkeypatch):
    monkeypatch.setattr(chan_mod, "API_DELAY_S", 0)
    api = Api({"https://a.4cdn.org/wsg/catalog.json": CATALOG,
               "https://a.4cdn.org/wsg/thread/2.json": THREAD2})
    ctx = make_ctx(tmp_path, db, FakeRunner(), http=api)
    res = await Chan().fetch("https://i.4cdn.org/wsg/1700001000000.webm", ctx.workdir, ctx)
    assert res.caption == "`funny cat.webm \n✉:From wsg - Webm thread`"
    assert "https://a.4cdn.org/wsg/thread/3.json" not in api.calls      # thread 3 started after the upload


@pytest.mark.anyio
async def test_chan_falls_back_to_board_when_thread_not_found(tmp_path, db, monkeypatch):
    monkeypatch.setattr(chan_mod, "API_DELAY_S", 0)
    ctx = make_ctx(tmp_path, db, FakeRunner(), http=Api({}))          # API unreachable
    res = await Chan().fetch("https://i.4cdn.org/wsg/1700001000000.webm", ctx.workdir, ctx)
    assert res.caption == "`1700001000000.webm \n✉:From wsg`" and res.items


def test_microsecond_file_names_like_4chan_uses_now():
    tim = 1788619288635123                                     # the 16-digit name from the real log
    catalog = [{"threads": [{"no": 7, "time": 1788610000, "last_modified": 1788700000, "sub": "Webm"},
                            {"no": 8, "time": 1788700001, "last_modified": 1788800000}]}]
    assert [t["no"] for t in candidate_threads(catalog, tim)] == [7]


@pytest.mark.anyio
async def test_not_found_says_why_in_the_log(tmp_path, db, monkeypatch, caplog):
    import logging
    monkeypatch.setattr(chan_mod, "API_DELAY_S", 0)
    api = Api({"https://a.4cdn.org/wsg/catalog.json": [{"threads": []}]})
    ctx = make_ctx(tmp_path, db, FakeRunner(), http=api)
    with caplog.at_level(logging.INFO):
        await Chan().fetch("https://i.4cdn.org/wsg/1788619288635123.webm", ctx.workdir, ctx)
    assert "no live thread was active then" in caplog.text
