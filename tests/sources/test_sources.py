import json
import pathlib

import pytest

from fakes import FakeRunner, tool
from helpers import make_ctx
from pochi.core.errors import InstagramResting, SessionExpired, SiteCoolingDown, ToolFailed, Unsupported
from pochi.core.router import default_router
from pochi.engines.runner import RunResult
from pochi.sources import base
from pochi.sources.instagram import Instagram
from pochi.sources.tiktok import TikTok
from pochi.sources.twitch_clips import TwitchClips
from pochi.sources.twitter import Twitter
from pochi.sources.youtube import YouTube
from pochi.storage.db import Database

ROUTES = [
    ("https://www.instagram.com/reel/ABC123/?igsh=xx", "instagram", "https://www.instagram.com/reel/ABC123/"),
    ("https://www.instagram.com/reels/ABC123/", "instagram", "https://www.instagram.com/reel/ABC123/"),
    ("https://www.instagram.com/someone/p/ABC123/", "instagram", "https://www.instagram.com/p/ABC123/"),
    ("https://instagram.com/stories/user/3333/", "instagram", "https://www.instagram.com/stories/user/3333/"),
    ("https://twitter.com/u/status/123?s=20", "twitter", "https://x.com/u/status/123"),
    ("https://vxtwitter.com/u/status/123/photo/1", "twitter", "https://x.com/u/status/123"),
    ("https://youtu.be/abc?si=zz&t=5", "youtube", "https://youtu.be/abc?t=5"),
    ("https://www.youtube.com/watch?v=abc&list=PL1&t=3", "youtube", "https://www.youtube.com/watch?v=abc&t=3"),
    ("https://www.youtube.com/shorts/xyz", "youtube", "https://www.youtube.com/shorts/xyz"),
    ("https://www.tiktok.com/@u/video/1", "tiktok", None),
    ("https://v.redd.it/abc", "reddit", None),
    ("https://www.reddit.com/r/a/comments/b/c/", "reddit", None),
    ("https://fb.watch/abc/", "facebook", None),
    ("https://www.erome.com/a/abc", "erome", None),
    ("https://i.4cdn.org/wsg/1700000000000.webm", "chan", None),
    ("https://clips.twitch.tv/Slug-abc", "twitch_clips", None),
    ("https://www.twitch.tv/chan/clip/Slug-abc", "twitch_clips", None),
    ("https://www.twitch.tv/chan", "twitch_clips", None),
    ("https://example.org/video", "generic", None),
]


@pytest.mark.parametrize("url,name,norm", ROUTES)
def test_routes(url, name, norm):
    src = default_router().route(url)
    assert src.name == name
    if norm:
        assert src.normalize(url) == norm


@pytest.fixture
async def db(tmp_path):
    d = await Database.open(tmp_path / "s.db")
    yield d
    await d.close()


def writes(files, rc=0, stderr=""):
    def run(argv):
        if argv[0] == "yt-dlp":
            outdir = pathlib.Path(argv[argv.index("-o") + 1]).parent
        else:
            outdir = pathlib.Path(argv[argv.index("-D") + 1])
        for name, content in files.items():
            (outdir / name).write_text(content)
        return RunResult(rc, "", stderr)
    return run


@pytest.mark.anyio
@pytest.mark.parametrize("url", ["https://www.twitch.tv/chan", "https://www.twitch.tv/videos/123"])
async def test_twitch_live_unsupported(tmp_path, db, url):
    ctx = make_ctx(tmp_path, db, FakeRunner())
    with pytest.raises(Unsupported):
        await TwitchClips().fetch(url, ctx.workdir, ctx)
    assert ctx.runner.calls == []


@pytest.mark.anyio
@pytest.mark.parametrize("url", ["https://www.instagram.com/someone/", "https://www.instagram.com/explore/"])
async def test_instagram_profile_unsupported(tmp_path, db, url):
    ctx = make_ctx(tmp_path, db, FakeRunner())
    with pytest.raises(Unsupported):
        await Instagram().fetch(url, ctx.workdir, ctx)
    assert ctx.runner.calls == [] and (await ctx.ig_guard.status()).used_today == 0


@pytest.mark.anyio
async def test_x_profile_and_youtube_playlist_unsupported(tmp_path, db):
    ctx = make_ctx(tmp_path, db, FakeRunner())
    with pytest.raises(Unsupported):
        await Twitter().fetch("https://x.com/someone", ctx.workdir, ctx)
    with pytest.raises(Unsupported):
        await YouTube().fetch("https://www.youtube.com/playlist?list=PL1", ctx.workdir, ctx)


@pytest.mark.anyio
async def test_instagram_success_caption_and_pacing(tmp_path, db):
    meta = json.dumps({"username": "cat.lover", "description": "my cat"})
    runner = FakeRunner().add(tool("yt-dlp"), NO_YTDLP).add(tool("gallery-dl"), writes({"instagram_1_01.jpg": "x", "instagram_1_01.jpg.json": meta}))
    ctx = make_ctx(tmp_path, db, runner)
    res = await Instagram().fetch("https://www.instagram.com/p/ABC/", ctx.workdir, ctx)
    assert [i.kind for i in res.items] == ["photo"] and "@cat.lover" in res.caption and res.source == "instagram"
    argv = gdl_calls(runner)[0]
    assert "extractor.user-agent=UA/1" in argv and "--sleep-request" in argv
    i = argv.index("--retries")
    assert argv[i + 1] == "0"   # 🔁 a refusal isn't asked again on the spot: Pochi reads it and rests instead
    assert (await ctx.ig_guard.status()).state == "waiting" and ctx.reports == ["downloading"]


@pytest.mark.anyio
async def test_instagram_no_fallback_and_inspects_first(tmp_path, db):
    runner = FakeRunner().add(tool("yt-dlp"), NO_YTDLP).add(tool("gallery-dl"), RunResult(1, "", "[instagram][error] HTTP 429 Too Many Requests"))
    ctx = make_ctx(tmp_path, db, runner)
    with pytest.raises(SiteCoolingDown):
        await Instagram().fetch("https://www.instagram.com/p/ABC/", ctx.workdir, ctx)
    assert len(gdl_calls(runner)) == 1
    assert (await ctx.ig_guard.status()).state == "cooling"


@pytest.mark.anyio
async def test_instagram_end_request_called_on_failure(tmp_path, db):
    runner = FakeRunner().add(tool("yt-dlp"), NO_YTDLP).add(tool("gallery-dl"), RunResult(1, "", "weird failure"))
    ctx = make_ctx(tmp_path, db, runner)
    with pytest.raises(ToolFailed):
        await Instagram().fetch("https://www.instagram.com/p/ABC/", ctx.workdir, ctx)
    assert (await ctx.ig_guard.status()).state == "waiting" and len(gdl_calls(runner)) == 1


NO_YTDLP = RunResult(1, "", "ERROR: [Instagram] ABC: Requested content is not available, login required")


def gdl_calls(runner):
    """The gallery-dl runs (yt-dlp's logged-out try comes first for posts and reels)."""
    return [c for c in runner.calls if c[0] == "gallery-dl"]


def with_cookies(ctx):
    ctx.settings.secrets_dir.mkdir(parents=True)
    ctx.settings.ig_cookies.write_text("c")


LOGIN = RunResult(1, "", "[instagram][error] HTTP redirect to login page (https://www.instagram.com/accounts/login/)")


@pytest.mark.anyio
async def test_instagram_tries_without_the_account_first(tmp_path, db):
    """A public post comes without cookies: her account is never used, and it doesn't count for the day."""
    runner = FakeRunner().add(tool("yt-dlp"), NO_YTDLP).add(tool("gallery-dl"), writes({"a_1_01.mp4": "x"}))
    ctx = make_ctx(tmp_path, db, runner)
    with_cookies(ctx)
    await Instagram().fetch("https://www.instagram.com/p/ABC/", ctx.workdir, ctx)
    assert len(gdl_calls(runner)) == 1 and str(ctx.settings.ig_cookies) not in gdl_calls(runner)[0]
    assert (await ctx.ig_guard.status()).used_today == 0


@pytest.mark.anyio
async def test_instagram_uses_the_account_only_when_it_has_to(tmp_path, db):
    runner = FakeRunner().add(tool("yt-dlp"), NO_YTDLP).add(tool("gallery-dl"), [LOGIN, writes({"a_1_01.mp4": "x"})])
    ctx = make_ctx(tmp_path, db, runner)
    with_cookies(ctx)
    await Instagram().fetch("https://www.instagram.com/p/ABC/", ctx.workdir, ctx)
    assert len(gdl_calls(runner)) == 2 and str(ctx.settings.ig_cookies) in gdl_calls(runner)[1]
    assert (await ctx.ig_guard.status()).used_today == 1


@pytest.mark.anyio
async def test_instagram_paused_never_touches_the_account(tmp_path, db):
    """⏸️ Paused: the link is tried without cookies only; if it needs a login, the friend hears why."""
    runner = FakeRunner().add(tool("yt-dlp"), NO_YTDLP).add(tool("gallery-dl"), LOGIN)
    ctx = make_ctx(tmp_path, db, runner)
    with_cookies(ctx)
    await ctx.ig_guard.set_paused(True)
    with pytest.raises(InstagramResting):
        await Instagram().fetch("https://www.instagram.com/p/ABC/", ctx.workdir, ctx)
    assert len(gdl_calls(runner)) == 1 and (await ctx.ig_guard.status()).used_today == 0


@pytest.mark.anyio
async def test_instagram_paused_still_downloads_public_posts(tmp_path, db):
    runner = FakeRunner().add(tool("gallery-dl"), writes({"a_1_01.mp4": "x"}))
    ctx = make_ctx(tmp_path, db, runner)
    with_cookies(ctx)
    await ctx.ig_guard.set_paused(True)
    res = await Instagram().fetch("https://www.instagram.com/p/ABC/", ctx.workdir, ctx)
    assert res.items


@pytest.mark.anyio
async def test_a_session_warning_pauses_the_account_on_the_spot(tmp_path, db):
    """🚨 The first warning from Instagram (logged out, checkpoint…) pauses the account by itself."""
    warning = RunResult(1, "", "[instagram][error] HTTP redirect to home page (https://www.instagram.com/)")
    runner = FakeRunner().add(tool("gallery-dl"), [LOGIN, warning])
    ctx = make_ctx(tmp_path, db, runner)
    with_cookies(ctx)
    with pytest.raises(SessionExpired) as e:
        await Instagram().fetch("https://www.instagram.com/p/ABC/", ctx.workdir, ctx)
    assert e.value.first_detection
    assert await ctx.ig_guard.paused() == "auto"


@pytest.mark.anyio
async def test_a_login_wall_without_the_account_doesnt_pause_anything(tmp_path, db):
    runner = FakeRunner().add(tool("yt-dlp"), NO_YTDLP).add(tool("gallery-dl"), LOGIN)
    ctx = make_ctx(tmp_path, db, runner)                      # no cookies at all
    with pytest.raises(SessionExpired):
        await Instagram().fetch("https://www.instagram.com/p/ABC/", ctx.workdir, ctx)
    assert await ctx.ig_guard.paused() is None and len(gdl_calls(runner)) == 1


STRANGER_WAIT = RunResult(1, "", "[instagram][error] 429 Too Many Requests: Please wait a few minutes")


@pytest.mark.anyio
async def test_a_wait_for_the_stranger_doesnt_rest_instagram(tmp_path, db):
    """Instagram tells cookie-less visitors to wait all the time: that's no reason to rest all of Instagram.
    (It did, doubling up to 12 hours, so every link said 'cooldown' before even trying.)"""
    runner = FakeRunner().add(tool("yt-dlp"), NO_YTDLP).add(tool("gallery-dl"), [STRANGER_WAIT, writes({"a_1_01.mp4": "x"})])
    ctx = make_ctx(tmp_path, db, runner)
    with_cookies(ctx)
    res = await Instagram().fetch("https://www.instagram.com/p/ABC/", ctx.workdir, ctx)
    assert res.items and str(ctx.settings.ig_cookies) in gdl_calls(runner)[1]
    assert (await ctx.ig_guard.status()).state != "cooling"


@pytest.mark.anyio
async def test_after_a_wait_the_next_links_skip_the_stranger_try(tmp_path, db):
    runner = FakeRunner().add(tool("yt-dlp"), NO_YTDLP).add(tool("gallery-dl"), [STRANGER_WAIT, writes({"a_1_01.mp4": "x"}),
                                                   writes({"b_1_01.mp4": "x"})])
    ctx = make_ctx(tmp_path, db, runner)
    with_cookies(ctx)
    await Instagram().fetch("https://www.instagram.com/p/ABC/", ctx.workdir, ctx)
    await Instagram().fetch("https://www.instagram.com/p/DEF/", ctx.workdir / "2", ctx)
    assert len(gdl_calls(runner)) == 3 and str(ctx.settings.ig_cookies) in gdl_calls(runner)[2]


@pytest.mark.anyio
async def test_a_wait_for_the_stranger_while_paused_tells_the_friend_why(tmp_path, db):
    runner = FakeRunner().add(tool("gallery-dl"), STRANGER_WAIT)
    ctx = make_ctx(tmp_path, db, runner)
    with_cookies(ctx)
    await ctx.ig_guard.set_paused(True)
    with pytest.raises(InstagramResting):
        await Instagram().fetch("https://www.instagram.com/p/ABC/", ctx.workdir, ctx)
    assert (await ctx.ig_guard.status()).state != "cooling"


@pytest.mark.anyio
async def test_a_rate_limit_on_her_account_still_rests_instagram(tmp_path, db):
    runner = FakeRunner().add(tool("gallery-dl"), [LOGIN, RunResult(1, "", "[instagram][error] HTTP 429 Too Many Requests")])
    ctx = make_ctx(tmp_path, db, runner)
    with_cookies(ctx)
    with pytest.raises(SiteCoolingDown):
        await Instagram().fetch("https://www.instagram.com/p/ABC/", ctx.workdir, ctx)


class ShareHttp:
    async def final_url(self, url, *, headers=None, cookie_file=None, timeout=20):
        return "https://www.instagram.com/reel/RES/?igsh=1"


@pytest.mark.anyio
async def test_instagram_share_resolved(tmp_path, db):
    runner = FakeRunner().add(tool("gallery-dl"), writes({"a_1_01.mp4": "x"}))
    ctx = make_ctx(tmp_path, db, runner, http=ShareHttp(), ig_min_gap_s=0, ig_max_gap_s=0)
    res = await Instagram().fetch("https://www.instagram.com/share/reel/zzz/", ctx.workdir, ctx)
    assert runner.calls[0][-1] == "https://www.instagram.com/reel/RES/"
    assert "https://www.instagram.com/reel/RES/" in res.cache_keys


@pytest.mark.anyio
async def test_x_session_death_skips_fallback(tmp_path, db):
    runner = FakeRunner().add(tool("gallery-dl"), RunResult(1, "", "HTTP Error 401 Unauthorized: login required"))
    ctx = make_ctx(tmp_path, db, runner)
    with pytest.raises(SessionExpired) as e:
        await Twitter().fetch("https://x.com/u/status/1", ctx.workdir, ctx)
    assert e.value.first_detection and [c[0] for c in runner.calls] == ["gallery-dl"]
    assert await ctx.sessions.needs_cookies("x")


@pytest.mark.anyio
async def test_x_paused_does_not_run(tmp_path, db):
    ctx = make_ctx(tmp_path, db, FakeRunner())
    await ctx.sessions.mark_needs_cookies("x")
    with pytest.raises(SessionExpired):
        await Twitter().fetch("https://x.com/u/status/1", ctx.workdir, ctx)
    assert ctx.runner.calls == []


@pytest.mark.anyio
async def test_x_fallback_to_ytdlp(tmp_path, db):
    runner = (FakeRunner().add(tool("gallery-dl"), RunResult(1, "", "No results"))
              .add(tool("yt-dlp"), writes({"1.mp4": "v", "1.info.json": json.dumps({"uploader": "U", "title": "t"})})))
    ctx = make_ctx(tmp_path, db, runner)
    res = await Twitter().fetch("https://x.com/u/status/1", ctx.workdir, ctx)
    assert [c[0] for c in runner.calls] == ["gallery-dl", "yt-dlp"] and res.items[0].kind == "video"


@pytest.mark.anyio
async def test_network_error_retries_once_then_fallback(tmp_path, db, monkeypatch):
    monkeypatch.setattr(base, "RETRY_DELAY_S", 0)
    runner = (FakeRunner().add(tool("yt-dlp"), RunResult(1, "", "Connection reset by peer"))
              .add(tool("gallery-dl"), writes({"t_1_01.mp4": "v"})))
    ctx = make_ctx(tmp_path, db, runner)
    res = await TikTok().fetch("https://www.tiktok.com/@u/video/1", ctx.workdir, ctx)
    assert [c[0] for c in runner.calls] == ["yt-dlp", "yt-dlp", "gallery-dl"] and len(res.items) == 1


@pytest.mark.anyio
async def test_unsupported_from_engine_does_not_fallback(tmp_path, db):
    # X: gallery-dl first; "unsupported" there means yt-dlp won't do better, so stop right away.
    runner = FakeRunner().add(tool("gallery-dl"), RunResult(1, "", "[error] No suitable extractor found"))
    ctx = make_ctx(tmp_path, db, runner)
    with pytest.raises(Unsupported):
        await Twitter().fetch("https://x.com/u/status/1", ctx.workdir, ctx)
    assert len(runner.calls) == 1


@pytest.mark.anyio
async def test_youtube_caption(tmp_path, db):
    runner = FakeRunner().add(tool("yt-dlp"), writes(
        {"abc.mp4": "v", "abc.info.json": json.dumps({"uploader": "Chan", "title": "Hello"})}))
    ctx = make_ctx(tmp_path, db, runner)
    res = await YouTube().fetch("https://youtu.be/abc", ctx.workdir, ctx)
    assert res.caption == "🔴 <b>Chan</b>\n<i>Hello</i>"


@pytest.mark.anyio
async def test_reddit_uses_cookies_for_both_engines(tmp_path, db, monkeypatch):
    monkeypatch.setattr(base, "RETRY_DELAY_S", 0)
    from pochi.engines import reddit_api
    seen = []

    def blocked(cookies):
        seen.append(cookies)
        raise OSError("blocked")                     # post data unavailable -> gallery-dl
    monkeypatch.setattr(reddit_api, "make_fetcher", blocked)
    from pochi.sources.reddit import Reddit
    runner = (FakeRunner().add(tool("yt-dlp"), RunResult(1, "", "ERROR: [Reddit] abc: No video formats found"))
              .add(tool("gallery-dl"), writes({"reddit_1_01.jpg": "x"})))
    ctx = make_ctx(tmp_path, db, runner)
    ctx.settings.secrets_dir.mkdir(parents=True)
    ctx.settings.reddit_cookies.write_text("c")
    await Reddit().fetch("https://www.reddit.com/r/a/comments/b/c/", ctx.workdir, ctx)
    assert [c[0] for c in runner.calls] == ["yt-dlp", "gallery-dl"]
    assert all(str(ctx.settings.reddit_cookies) in c for c in runner.calls)
    assert seen == [ctx.settings.reddit_cookies]       # the image path gets the cookies too


@pytest.mark.anyio
async def test_reddit_runs_without_cookies_when_missing(tmp_path, db):
    from pochi.sources.reddit import Reddit
    runner = FakeRunner().add(tool("yt-dlp"), writes({"a.mp4": "v"}))
    ctx = make_ctx(tmp_path, db, runner)
    await Reddit().fetch("https://www.reddit.com/r/a/comments/b/c/", ctx.workdir, ctx)
    assert "--cookies" not in runner.calls[0]


def test_cookie_sites_listing():
    from pochi.guards.cookies import COOKIE_SITES
    assert COOKIE_SITES == ("instagram", "x", "reddit")


@pytest.mark.anyio
async def test_fallback_log_shows_primary_error(tmp_path, db, caplog):
    import logging
    runner = (FakeRunner().add(tool("yt-dlp"), RunResult(1, "", "WARNING: x\nERROR: [Reddit] abc: HTTP Error 403: Blocked"))
              .add(tool("gallery-dl"), writes({"t_1_01.mp4": "v"})))
    ctx = make_ctx(tmp_path, db, runner)
    with caplog.at_level(logging.INFO):
        await TikTok().fetch("https://www.tiktok.com/@u/video/1", ctx.workdir, ctx)
    assert "HTTP Error 403: Blocked" in caplog.text


@pytest.mark.anyio
@pytest.mark.parametrize("available", [True, False])
async def test_reddit_impersonates_browser_when_possible(tmp_path, db, monkeypatch, available):
    from pochi.engines import ytdlp as y
    from pochi.sources.reddit import Reddit
    monkeypatch.setattr(y, "impersonation_available", lambda: available)
    runner = FakeRunner().add(tool("yt-dlp"), writes({"a.mp4": "v"}))
    ctx = make_ctx(tmp_path, db, runner)
    await Reddit().fetch("https://www.reddit.com/r/a/comments/b/c/", ctx.workdir, ctx)
    argv = runner.calls[0]
    assert ("--impersonate" in argv) == available
    if available:
        assert argv[argv.index("--impersonate") + 1] == "chrome"


@pytest.mark.anyio
async def test_generic_falls_back_to_gallerydl_with_caps(tmp_path, db):
    from pochi.sources.generic import Generic
    runner = (FakeRunner().add(tool("yt-dlp"), RunResult(1, "", "ERROR: Unsupported URL: https://bunkr.cr/a/x"))
              .add(tool("gallery-dl"), writes({"bunkr_1_01.mp4": "v"})))
    ctx = make_ctx(tmp_path, db, runner)
    res = await Generic().fetch("https://bunkr.cr/a/x", ctx.workdir, ctx)
    gdl = runner.calls[1]
    assert gdl[0] == "gallery-dl" and gdl[gdl.index("--range") + 1] == "1-10" and "--filesize-max" in gdl
    assert len(res.items) == 1


@pytest.mark.anyio
async def test_generic_unsupported_by_both(tmp_path, db):
    from pochi.sources.generic import Generic
    runner = (FakeRunner().add(tool("yt-dlp"), RunResult(1, "", "ERROR: Unsupported URL: https://x.example/"))
              .add(tool("gallery-dl"), RunResult(1, "", "[error] No suitable extractor found for 'https://x.example/'")))
    ctx = make_ctx(tmp_path, db, runner)
    with pytest.raises(Unsupported):
        await Generic().fetch("https://x.example/", ctx.workdir, ctx)


@pytest.mark.anyio
async def test_when_the_account_cant_be_used_she_always_tries_without_it(tmp_path, db):
    """Logged out (or paused) + cookie-less tries resting: that try is the only chance, so she still makes it."""
    runner = FakeRunner().add(tool("gallery-dl"), writes({"a_1_01.mp4": "x"}))
    ctx = make_ctx(tmp_path, db, runner)
    with_cookies(ctx)
    await ctx.ig_guard.stranger_told_to_wait()
    await ctx.ig_guard.sessions.mark_needs_cookies("instagram")
    res = await Instagram().fetch("https://www.instagram.com/p/ABC/", ctx.workdir, ctx)
    assert res.items and str(ctx.settings.ig_cookies) not in runner.calls[0]


@pytest.mark.anyio
async def test_a_public_reel_comes_through_yt_dlp_without_the_account(tmp_path, db):
    """Like v1: yt-dlp gets public reels logged out far more often than gallery-dl does (Instagram turns
    logged-out gallery-dl away almost every time, so links fell through to 'needs the account')."""
    info = json.dumps({"channel": "cutecat", "description": "hi", "title": "Video by cutecat"})
    runner = FakeRunner().add(tool("yt-dlp"), writes({"r.mp4": "v", "r.info.json": info}))
    ctx = make_ctx(tmp_path, db, runner)
    with_cookies(ctx)
    res = await Instagram().fetch("https://www.instagram.com/reel/ABC/", ctx.workdir, ctx)
    assert [c[0] for c in runner.calls] == ["yt-dlp"] and res.items[0].kind == "video"
    assert str(ctx.settings.ig_cookies) not in runner.calls[0] and "--cookies" not in runner.calls[0]
    assert "cutecat" in res.caption and (await ctx.ig_guard.status()).used_today == 0


@pytest.mark.anyio
async def test_when_yt_dlp_cant_gallery_dl_tries_without_the_account_next(tmp_path, db):
    runner = (FakeRunner().add(tool("yt-dlp"), RunResult(1, "", "ERROR: [Instagram] ABC: login required"))
              .add(tool("gallery-dl"), writes({"a_1_01.jpg": "x"})))
    ctx = make_ctx(tmp_path, db, runner)
    with_cookies(ctx)
    res = await Instagram().fetch("https://www.instagram.com/p/ABC/", ctx.workdir, ctx)
    assert [c[0] for c in runner.calls] == ["yt-dlp", "gallery-dl"] and res.items
    assert str(ctx.settings.ig_cookies) not in runner.calls[1]


@pytest.mark.anyio
async def test_stories_skip_yt_dlp(tmp_path, db):
    runner = FakeRunner().add(tool("gallery-dl"), writes({"a_1_01.mp4": "x"}))
    ctx = make_ctx(tmp_path, db, runner)
    with_cookies(ctx)
    await Instagram().fetch("https://www.instagram.com/stories/someone/123/", ctx.workdir, ctx)
    assert [c[0] for c in runner.calls] == ["gallery-dl"]
