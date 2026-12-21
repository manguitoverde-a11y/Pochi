"""🧪 Discord: a fix is only posted once it's been tested, the way Discord itself would read it."""
import pytest

from pochi.core.errors import InvalidInput, TimedOut
from pochi.discord.probe import DISCORD_UA, Health, first_working, works
from pochi.text import messages as M

pytestmark = pytest.mark.anyio

VIDEO = '<html><head><meta property="og:video" content="https://v.example/a.mp4"></head></html>'
PICTURE = "<meta content='https://i.example/a.jpg' property='og:image'>"
PLAYER = '<meta name="twitter:player" content="https://p.example">'
EMPTY = "<html><head><title>Log in</title></head></html>"


class Http:
    def __init__(self, pages):
        self.pages, self.calls = pages, []

    async def get_text(self, url, *, timeout=15, headers=None, max_bytes=3_000_000):
        self.calls.append((url, timeout, headers, max_bytes))
        page = self.pages.get(url, EMPTY)
        if isinstance(page, Exception):
            raise page
        return page


async def ok(url):
    return None


@pytest.mark.parametrize("page,expected", [(VIDEO, True), (PICTURE, True), (PLAYER, True), (EMPTY, False),
                                           (TimedOut("page"), False), (RuntimeError("boom"), False)])
async def test_a_fix_works_only_with_a_real_preview(page, expected):
    http = Http({"https://f.example/1": page})
    assert await works(http, "https://f.example/1", check=ok) is expected


async def test_asks_like_discord_does_quickly_and_reads_little():
    http = Http({"https://f.example/1": VIDEO})
    await works(http, "https://f.example/1", check=ok)
    url, timeout, headers, max_bytes = http.calls[0]
    assert headers["User-Agent"] == DISCORD_UA and "Discordbot" in DISCORD_UA
    assert timeout <= 3 and max_bytes <= 64 * 1024


async def test_private_addresses_are_never_opened():
    async def refuse(url):
        raise InvalidInput(M.PRIVATE_NETWORK)
    http = Http({"https://f.example/1": VIDEO})
    assert await works(http, "https://f.example/1", check=refuse) is False and http.calls == []


def test_a_fixer_that_keeps_failing_rests_for_a_while():
    now = [1000.0]
    h = Health(clock=lambda: now[0])
    for _ in range(2):
        h.failed("f.example")
    assert not h.skip("f.example")
    h.failed("f.example")
    assert h.skip("f.example")
    now[0] += 1801
    assert not h.skip("f.example")


def test_one_success_forgives_the_failures():
    h = Health(clock=lambda: 0.0)
    h.failed("f.example"); h.failed("f.example"); h.ok("f.example"); h.failed("f.example")
    assert not h.skip("f.example")


async def test_the_next_fixer_is_tried_and_resting_ones_skipped():
    http = Http({"https://a.example/1": EMPTY, "https://b.example/1": VIDEO, "https://c.example/1": VIDEO})
    h = Health(clock=lambda: 0.0)
    assert await first_working(http, ["https://a.example/1", "https://b.example/1"], h, ok) == "https://b.example/1"
    for _ in range(3):
        h.failed("b.example")
    assert await first_working(http, ["https://b.example/1", "https://c.example/1"], h, ok) == "https://c.example/1"
    assert [c[0] for c in http.calls][-1] == "https://c.example/1"
    assert await first_working(http, ["https://a.example/1"], h, ok) is None
