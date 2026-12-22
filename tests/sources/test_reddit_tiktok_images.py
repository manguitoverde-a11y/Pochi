import json
import pathlib

import pytest

from fakes import FakeRunner, tool
from helpers import make_ctx
from pochi.engines import reddit_api
from pochi.engines.reddit_api import media_from_post, post_id
from pochi.engines.runner import RunResult
from pochi.sources.reddit import Reddit
from pochi.sources.tiktok import TikTok
from pochi.storage.db import Database

NO_VIDEO = RunResult(1, "", "ERROR: [Reddit] 1abc: No video formats found!")


def listing(post):
    return [{"data": {"children": [{"kind": "t3", "data": post}]}}, {"data": {"children": []}}]


IMAGE_POST = {"id": "1abc", "subreddit": "pics", "title": "My dog", "url_overridden_by_dest": "https://i.redd.it/dog.jpg",
              "post_hint": "image"}
GALLERY_POST = {"id": "2gal", "subreddit": "aww", "title": "Two cats", "is_gallery": True,
                "gallery_data": {"items": [{"media_id": "bbb"}, {"media_id": "aaa"}, {"media_id": "ccc"}]},
                "media_metadata": {
                    "aaa": {"status": "valid", "e": "Image", "m": "image/png", "s": {"u": "https://preview.redd.it/aaa.png?width=1&s=x"}},
                    "bbb": {"status": "valid", "e": "Image", "m": "image/jpg", "s": {"u": "https://preview.redd.it/bbb.jpg?width=1&s=y"}},
                    "ccc": {"status": "valid", "e": "AnimatedImage", "m": "image/gif",
                            "s": {"gif": "https://i.redd.it/ccc.gif", "mp4": "https://preview.redd.it/ccc.gif?format=mp4&s=z"}}}}


@pytest.mark.parametrize("url,expected", [
    ("https://www.reddit.com/r/pics/comments/1abc/my_dog/", "1abc"),
    ("https://old.reddit.com/r/pics/comments/1abc/", "1abc"),
    ("https://redd.it/1abc", "1abc"),
    ("https://www.reddit.com/r/pics/s/ShareCode", None),     # share link: must be resolved first
])
def test_post_id(url, expected):
    assert post_id(url) == expected


def test_single_image():
    assert media_from_post(IMAGE_POST) == [("https://i.redd.it/dog.jpg", "photo")]


def test_gallery_keeps_gallery_order_and_uses_mp4_for_gifs():
    assert media_from_post(GALLERY_POST) == [
        ("https://preview.redd.it/bbb.jpg?width=1&s=y", "photo"),
        ("https://preview.redd.it/aaa.png?width=1&s=x", "photo"),
        ("https://preview.redd.it/ccc.gif?format=mp4&s=z", "video")]


def test_crosspost_uses_the_original():
    post = {"id": "x", "crosspost_parent_list": [IMAGE_POST]}
    assert media_from_post(post) == [("https://i.redd.it/dog.jpg", "photo")]


def test_text_post_has_no_media():
    assert media_from_post({"id": "t", "selftext": "hello", "url": "https://www.reddit.com/r/a/comments/t/x/"}) == []


class FakeFetcher:
    def __init__(self, pages, fail=False):
        self.pages, self.fail, self.calls = pages, fail, []

    def final_url(self, url):
        return self.pages.get(("final", url), url)

    def get_json(self, url):
        self.calls.append(url)
        if self.fail:
            raise OSError("blocked")
        return self.pages[url]

    def download(self, url, dest, max_bytes):
        self.calls.append(url)
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(b"img")
        return dest


@pytest.fixture
async def db(tmp_path):
    d = await Database.open(tmp_path / "r.db")
    yield d
    await d.close()


@pytest.mark.anyio
async def test_reddit_image_post_via_json_not_gallerydl(tmp_path, db, monkeypatch):
    fetcher = FakeFetcher({"https://www.reddit.com/comments/1abc.json?raw_json=1": listing(IMAGE_POST)})
    monkeypatch.setattr(reddit_api, "make_fetcher", lambda cookies: fetcher)
    runner = FakeRunner().add(tool("yt-dlp"), NO_VIDEO)
    ctx = make_ctx(tmp_path, db, runner)
    res = await Reddit().fetch("https://www.reddit.com/r/pics/comments/1abc/my_dog/", ctx.workdir, ctx)
    assert [i.kind for i in res.items] == ["photo"] and res.items[0].path.suffix == ".jpg"
    assert [c[0] for c in runner.calls] == ["yt-dlp"]                      # gallery-dl never needed
    assert res.caption == "🟧 <b>r/pics</b>\n<i>My dog</i>"


@pytest.mark.anyio
async def test_reddit_gallery_in_order(tmp_path, db, monkeypatch):
    fetcher = FakeFetcher({"https://www.reddit.com/comments/2gal.json?raw_json=1": listing(GALLERY_POST)})
    monkeypatch.setattr(reddit_api, "make_fetcher", lambda cookies: fetcher)
    ctx = make_ctx(tmp_path, db, FakeRunner().add(tool("yt-dlp"), NO_VIDEO))
    res = await Reddit().fetch("https://www.reddit.com/r/aww/comments/2gal/two_cats/", ctx.workdir, ctx)
    assert [i.kind for i in res.items] == ["photo", "photo", "video"]
    assert [i.path.name for i in res.items] == ["2gal_01.jpg", "2gal_02.png", "2gal_03.mp4"]


@pytest.mark.anyio
async def test_reddit_share_link_is_resolved(tmp_path, db, monkeypatch):
    share = "https://www.reddit.com/r/pics/s/ShareCode"
    fetcher = FakeFetcher({("final", share): "https://www.reddit.com/r/pics/comments/1abc/my_dog/",
                           "https://www.reddit.com/comments/1abc.json?raw_json=1": listing(IMAGE_POST)})
    monkeypatch.setattr(reddit_api, "make_fetcher", lambda cookies: fetcher)
    ctx = make_ctx(tmp_path, db, FakeRunner().add(tool("yt-dlp"), NO_VIDEO))
    res = await Reddit().fetch(share, ctx.workdir, ctx)
    assert len(res.items) == 1


@pytest.mark.anyio
async def test_reddit_video_still_uses_ytdlp_only(tmp_path, db, monkeypatch):
    fetcher = FakeFetcher({})
    monkeypatch.setattr(reddit_api, "make_fetcher", lambda cookies: fetcher)

    def writes(argv):
        out = pathlib.Path(argv[argv.index("-o") + 1]).parent
        (out / "v.mp4").write_text("v")
        return RunResult(0, "", "")
    ctx = make_ctx(tmp_path, db, FakeRunner().add(tool("yt-dlp"), writes))
    res = await Reddit().fetch("https://www.reddit.com/r/a/comments/1abc/x/", ctx.workdir, ctx)
    assert res.items[0].kind == "video" and fetcher.calls == []


@pytest.mark.anyio
async def test_reddit_falls_back_to_gallerydl_when_json_blocked(tmp_path, db, monkeypatch):
    monkeypatch.setattr(reddit_api, "make_fetcher", lambda cookies: FakeFetcher({}, fail=True))

    def gdl(argv):
        out = pathlib.Path(argv[argv.index("-D") + 1])
        (out / "reddit_1abc_01.jpg").write_text("x")
        return RunResult(0, "", "")
    runner = FakeRunner().add(tool("yt-dlp"), NO_VIDEO).add(tool("gallery-dl"), gdl)
    ctx = make_ctx(tmp_path, db, runner)
    res = await Reddit().fetch("https://www.reddit.com/r/pics/comments/1abc/my_dog/", ctx.workdir, ctx)
    assert [c[0] for c in runner.calls] == ["yt-dlp", "gallery-dl"] and len(res.items) == 1


def gdl_photos(argv):
    out = pathlib.Path(argv[argv.index("-D") + 1])
    for n in ("tiktok_9_01.jpg", "tiktok_9_02.jpg", "tiktok_9_03.mp3"):
        (out / n).write_text("x")
    (out / "tiktok_9_01.jpg.json").write_text(json.dumps({"author": {"uniqueId": "dancer"}, "desc": "my trip"}))
    return RunResult(0, "", "")


@pytest.mark.anyio
async def test_tiktok_photo_link_goes_straight_to_gallerydl(tmp_path, db):
    runner = FakeRunner().add(tool("gallery-dl"), gdl_photos)
    ctx = make_ctx(tmp_path, db, runner)
    res = await TikTok().fetch("https://www.tiktok.com/@dancer/photo/9?lang=en", ctx.workdir, ctx)
    assert [c[0] for c in runner.calls] == ["gallery-dl"]
    assert [i.kind for i in res.items] == ["photo", "photo", "audio"]
    assert res.caption == "🎵 <b>@dancer</b>\n<i>my trip</i>"


@pytest.mark.anyio
async def test_tiktok_unsupported_by_ytdlp_tries_gallerydl(tmp_path, db):
    runner = (FakeRunner().add(tool("yt-dlp"), RunResult(1, "", "ERROR: Unsupported URL: https://vt.tiktok.com/x"))
              .add(tool("gallery-dl"), gdl_photos))
    ctx = make_ctx(tmp_path, db, runner)
    res = await TikTok().fetch("https://vt.tiktok.com/ZSabc/", ctx.workdir, ctx)
    assert [i.kind for i in res.items].count("photo") == 2


@pytest.mark.anyio
async def test_tiktok_music_only_from_ytdlp_means_a_slideshow(tmp_path, db):
    def audio_only(argv):
        out = pathlib.Path(argv[argv.index("-o") + 1]).parent
        (out / "9.m4a").write_text("a")
        return RunResult(0, "", "")
    runner = FakeRunner().add(tool("yt-dlp"), audio_only).add(tool("gallery-dl"), gdl_photos)
    ctx = make_ctx(tmp_path, db, runner)
    res = await TikTok().fetch("https://www.tiktok.com/@dancer/video/9", ctx.workdir, ctx)
    assert [c[0] for c in runner.calls] == ["yt-dlp", "gallery-dl"] and "photo" in [i.kind for i in res.items]


RATE_LIMITED = RunResult(1, "", "ERROR: [Reddit] 1ygshyw: Unable to download JSON metadata: HTTP Error 429: "
                                "Too Many Requests")


@pytest.mark.anyio
async def test_reddit_too_many_requests_stops_right_away_and_rests(tmp_path, db, monkeypatch):
    """Reddit says 'too many requests': don't try the other ways (same wall), rest Reddit instead."""
    from pochi.core.errors import SiteCoolingDown
    fetcher = FakeFetcher({})
    monkeypatch.setattr(reddit_api, "make_fetcher", lambda cookies: fetcher)
    runner = FakeRunner().add(tool("yt-dlp"), RATE_LIMITED)
    ctx = make_ctx(tmp_path, db, runner)
    with pytest.raises(SiteCoolingDown) as e:
        await Reddit().fetch("https://www.reddit.com/r/pics/comments/1abc/my_dog/", ctx.workdir, ctx)
    assert fetcher.calls == [] and "gallery-dl" not in [c[0] for c in runner.calls]
    assert 25 * 60 <= e.value.until - ctx.sessions.clock() <= 35 * 60          # about half an hour

    calls = len(runner.calls)                                                   # the next Reddit link
    with pytest.raises(SiteCoolingDown):
        await Reddit().fetch("https://www.reddit.com/r/pics/comments/2xyz/", ctx.workdir, ctx)
    assert len(runner.calls) == calls                                           # fails at once: Reddit isn't touched


@pytest.mark.anyio
async def test_reddit_network_security_block_counts_too(tmp_path, db, monkeypatch):
    from pochi.core.errors import SiteCoolingDown
    monkeypatch.setattr(reddit_api, "make_fetcher", lambda cookies: FakeFetcher({}, fail=True))
    blocked = RunResult(1, "", '[reddit][error] "You\'ve been blocked by network security."')
    runner = FakeRunner().add(tool("yt-dlp"), NO_VIDEO).add(tool("gallery-dl"), blocked)
    ctx = make_ctx(tmp_path, db, runner)
    with pytest.raises(SiteCoolingDown):
        await Reddit().fetch("https://www.reddit.com/r/pics/comments/1abc/my_dog/", ctx.workdir, ctx)
    assert await ctx.sessions.resting("reddit")


@pytest.mark.anyio
async def test_reddit_rest_doubles_when_it_happens_again(tmp_path, db):
    from pochi.guards.session import SessionState
    now = [1000.0]
    s = SessionState(db, clock=lambda: now[0])
    first = await s.rest("reddit") - now[0]
    now[0] += first + 1
    second = await s.rest("reddit") - now[0]
    assert second == 2 * first and await s.resting("reddit")
    now[0] += 3 * 86400                                                         # a quiet few days later: back to 30 min
    assert await s.rest("reddit") - now[0] == first


@pytest.mark.anyio
async def test_reddit_gives_up_fast_instead_of_retrying_for_minutes(tmp_path, db, monkeypatch):
    """⏱️ When Reddit stalls or limits us, yt-dlp's own retries (10, with ~20 s waits) took over 4 minutes
    before Pochi could rest Reddit. For Reddit: one retry and a 15 s wait, then Pochi decides."""
    monkeypatch.setattr(reddit_api, "make_fetcher", lambda cookies: FakeFetcher({}))
    seen = []

    def writes(argv):
        seen.append(argv)
        out = pathlib.Path(argv[argv.index("-o") + 1]).parent
        (out / "v.mp4").write_text("v")
        return RunResult(0, "", "")
    ctx = make_ctx(tmp_path, db, FakeRunner().add(tool("yt-dlp"), writes))
    await Reddit().fetch("https://www.reddit.com/r/a/comments/1abc/x/", ctx.workdir, ctx)
    argv = seen[0]
    for flag, value in (("--retries", "1"), ("--extractor-retries", "1"), ("--socket-timeout", "15")):
        assert argv[argv.index(flag) + 1] == value, flag


def test_other_sites_keep_yt_dlps_patient_defaults():
    from pochi.engines.ytdlp import build_command
    cmd = build_command("https://youtu.be/x", pathlib.Path("/tmp/o"))
    assert "--retries" not in cmd and "--socket-timeout" not in cmd
