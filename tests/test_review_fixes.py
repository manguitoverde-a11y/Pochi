"""Regression tests for findings from the final review."""
import asyncio
import json
import logging
import pathlib

import pytest

from fakes import FakeRunner, tool
from helpers import make_ctx
from vid_down.engines.runner import RunResult
from vid_down.guards.session import detect_rate_limit
from vid_down.logging import RedactingFilter, make_formatter
from vid_down.sources.instagram import Instagram
from vid_down.sources.twitter import Twitter
from vid_down.storage.db import Database


def test_429_inside_ids_is_not_a_rate_limit():
    assert not detect_rate_limit("/mnt/vid-down-ram/job-X/a/instagram_3429117_01.jpg")
    assert not detect_rate_limit("instagram_429_01.jpg")
    assert detect_rate_limit("[instagram][error] HTTP Error 429")


@pytest.fixture
async def db(tmp_path):
    d = await Database.open(tmp_path / "r.db")
    yield d
    await d.close()


def ok_with_stdout(stdout, files):
    def run(argv):
        out = pathlib.Path(argv[argv.index("-D") + 1])
        for n in files:
            (out / n).write_text("x")
        return RunResult(0, stdout, "")
    return run


@pytest.mark.anyio
async def test_instagram_success_stdout_never_triggers_cooldown(tmp_path, db):
    stdout = "instagram_3429117_01.jpg\n/x/rate limit checkpoint login_required.jpg\n"
    runner = FakeRunner().add(tool("gallery-dl"), ok_with_stdout(stdout, ["instagram_3429117_01.jpg"]))
    ctx = make_ctx(tmp_path, db, runner)
    await Instagram().fetch("https://www.instagram.com/p/ABC/", ctx.workdir, ctx)
    assert (await ctx.ig_guard.status()).state == "waiting"


@pytest.mark.anyio
async def test_x_success_stdout_never_pauses(tmp_path, db):
    runner = FakeRunner().add(tool("gallery-dl"), ok_with_stdout("/x/a/twitter_1_01 (401 login required).jpg\n",
                                                                 ["twitter_1_01.jpg"]))
    ctx = make_ctx(tmp_path, db, runner)
    await Twitter().fetch("https://x.com/u/status/1", ctx.workdir, ctx)
    assert not await ctx.sessions.needs_cookies("x")


class Http:
    async def final_url(self, url, *, headers=None, cookie_file=None, timeout=20):
        return "https://www.instagram.com/reel/C429x/"


@pytest.mark.anyio
async def test_share_url_with_429_is_not_a_cooldown(tmp_path, db):
    ctx = make_ctx(tmp_path, db, FakeRunner(), http=Http())
    assert await ctx.ig_guard.resolve_share("https://www.instagram.com/share/z/", ctx.http) == \
        "https://www.instagram.com/reel/C429x/"
    assert (await ctx.ig_guard.status()).state == "waiting"


def test_cookie_values_are_redacted(tmp_path):
    p = tmp_path / "c.txt"
    p.write_text(".instagram.com\tTRUE\t/\tTRUE\t0\tsessionid\tSESSIONSECRET123\n"
                 ".instagram.com\tTRUE\t/\tTRUE\t0\tcsrftoken\tCSRFSECRET456\n")
    from vid_down.guards.cookies import session_cookie_values
    vals = session_cookie_values(p)
    assert "SESSIONSECRET123" in vals and "CSRFSECRET456" in vals
    f = RedactingFilter(["tok"])
    f.add(vals)
    rec = logging.LogRecord("t", logging.INFO, __file__, 1, "cookie=%s", ("SESSIONSECRET123",), None)
    f.filter(rec)
    assert "SESSIONSECRET123" not in make_formatter().format(rec)
