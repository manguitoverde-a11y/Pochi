"""👀 Discord: the silent watcher. A message's text in, (shown link, tested fix) pairs out. No downloads, no words."""
from __future__ import annotations

import logging
from collections import OrderedDict

from .fixers import candidates, find_links, label, needs_opening
from .probe import Health, first_working

log = logging.getLogger(__name__)

OPEN_TIMEOUT_S = 5


class Watcher:
    def __init__(self, http, health: Health, check):
        """check: refuses addresses on private networks (the share link and every fix are checked)."""
        self.http, self.health, self.check = http, health, check

    async def _post_link(self, url: str) -> str | None:
        if not needs_opening(url):
            return url
        try:
            await self.check(url)
            return await self.http.final_url(url, timeout=OPEN_TIMEOUT_S)
        except Exception:
            return None

    async def fixes(self, text: str) -> list[tuple[str, str]]:
        found = []
        for url in find_links(text):
            post = await self._post_link(url)
            options = candidates(post) if post else []
            if not options:
                continue
            fixed = await first_working(self.http, options, self.health, self.check)
            if fixed:
                found.append((label(url), fixed))
        return found


def _escape(text: str) -> str:
    for ch in "\\[]()*_~`|<>":
        text = text.replace(ch, "\\" + ch)
    return text


def reply_text(fixes: list[tuple[str, str]]) -> str:
    """One masked link per line: the original shows, the fix gives Discord the preview."""
    return "\n".join(f"[{_escape(shown)}]({fixed})" for shown, fixed in fixes)


class Replies:
    """Which reply belongs to which message (the last `limit`), so deleting a message deletes the reply."""

    def __init__(self, limit: int = 1000):
        self.limit = limit
        self._map: OrderedDict[int, int] = OrderedDict()

    def add(self, message_id: int, reply_id: int) -> None:
        self._map[message_id] = reply_id
        while len(self._map) > self.limit:
            self._map.popitem(last=False)

    def pop(self, message_id: int) -> int | None:
        return self._map.pop(message_id, None)
