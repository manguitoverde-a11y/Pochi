"""👀 Discord: the silent watcher turns a message into (shown link, fixed link) pairs, and nothing else."""
import pytest

from pochi.discord.probe import Health
from pochi.discord.watcher import Replies, Watcher, reply_text

pytestmark = pytest.mark.anyio

VIDEO = '<meta property="og:video" content="https://v.example/a.mp4">'


class Http:
    def __init__(self, pages, redirects=None):
        self.pages, self.redirects, self.opened = pages, redirects or {}, []

    async def get_text(self, url, *, timeout=15, headers=None, max_bytes=3_000_000):
        return self.pages.get(url, "")

    async def final_url(self, url, *, headers=None, cookie_file=None, timeout=15):
        self.opened.append(url)
        return self.redirects.get(url, url)


async def ok(url):
    return None


def watcher(http):
    return Watcher(http, Health(clock=lambda: 0.0), ok)


async def test_only_the_links_that_can_be_fixed():
    http = Http({"https://fixupx.com/a/status/1": VIDEO})
    fixes = await watcher(http).fixes("https://x.com/a/status/1?s=20 and https://www.youtube.com/watch?v=x "
                                      "and https://x.com/b/status/2")
    assert fixes == [("x.com/a/status/1", "https://fixupx.com/a/status/1")]


async def test_share_links_are_opened_first():
    http = Http({"https://tnktok.com/@a/video/123": VIDEO},
                {"https://vm.tiktok.com/ZM1/": "https://www.tiktok.com/@a/video/123?_r=1"})
    fixes = await watcher(http).fixes("https://vm.tiktok.com/ZM1/")
    assert http.opened == ["https://vm.tiktok.com/ZM1/"]
    assert fixes == [("vm.tiktok.com/ZM1", "https://tnktok.com/@a/video/123")]   # they see what they sent


async def test_a_share_link_that_cant_be_opened_is_left_alone():
    class Broken(Http):
        async def final_url(self, url, **kw):
            raise RuntimeError("nope")
    assert await watcher(Broken({})).fixes("https://vm.tiktok.com/ZM1/") == []


async def test_nothing_to_fix_means_nothing():
    assert await watcher(Http({})).fixes("hello, no links here") == []


def test_reply_is_only_the_masked_links():
    text = reply_text([("x.com/a/status/1", "https://fixupx.com/a/status/1"),
                       ("tiktok.com/@a/video/[2]", "https://tnktok.com/@a/video/2")])
    assert text == ("[x.com/a/status/1](https://fixupx.com/a/status/1)\n"
                    "[tiktok.com/@a/video/\\[2\\]](https://tnktok.com/@a/video/2)")


def test_replies_remember_the_last_thousand():
    r = Replies(limit=3)
    for i in range(5):
        r.add(i, 100 + i)
    assert r.pop(0) is None and r.pop(4) == 104 and r.pop(4) is None
