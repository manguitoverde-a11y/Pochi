"""🧪 Discord: test a fix before posting it. The fixed link is opened the way Discord's preview reader opens it,
and it passes only if the page really carries a video or a picture. Fixers that keep failing rest a while."""
from __future__ import annotations

import logging
import re
import time
from urllib.parse import urlsplit

log = logging.getLogger(__name__)

DISCORD_UA = "Mozilla/5.0 (compatible; Discordbot/2.0; +https://discordapp.com)"
TIMEOUT_S = 3
READ_BYTES = 64 * 1024
_PREVIEW = re.compile(r"""<meta[^>]+(?:property|name)\s*=\s*["'](?:og:video[^"']*|twitter:player|og:image)["']""",
                      re.I)


class Health:
    """A fixer that fails `fail_limit` times in a row is skipped for `rest_s` seconds."""

    def __init__(self, fail_limit: int = 3, rest_s: float = 1800, clock=time.monotonic):
        self.fail_limit, self.rest_s, self.clock = fail_limit, rest_s, clock
        self._fails: dict[str, int] = {}
        self._until: dict[str, float] = {}

    def skip(self, host: str) -> bool:
        return self.clock() < self._until.get(host, 0)

    def ok(self, host: str) -> None:
        self._fails.pop(host, None)
        self._until.pop(host, None)

    def failed(self, host: str) -> None:
        self._fails[host] = self._fails.get(host, 0) + 1
        if self._fails[host] >= self.fail_limit:
            self._fails[host] = 0
            self._until[host] = self.clock() + self.rest_s
            log.info("Discord: the fixer %s keeps failing, resting it for %d min", host, self.rest_s // 60)


def has_preview(page: str) -> bool:
    return bool(_PREVIEW.search(page or ""))


async def works(http, url: str, *, check) -> bool:
    """check: refuses addresses on private networks (raises). Anything that goes wrong is just 'no'."""
    try:
        await check(url)
        page = await http.get_text(url, timeout=TIMEOUT_S, headers={"User-Agent": DISCORD_UA},
                                   max_bytes=READ_BYTES)
    except Exception:
        return False
    return has_preview(page)


async def first_working(http, fixes: list[str], health: Health, check) -> str | None:
    """The first fix that passes the test, skipping resting fixers. None: stay silent."""
    for url in fixes:
        host = urlsplit(url).hostname or ""
        if health.skip(host):
            continue
        if await works(http, url, check=check):
            health.ok(host)
            return url
        health.failed(host)
    return None
