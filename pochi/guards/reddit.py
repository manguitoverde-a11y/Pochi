"""🟧 The Reddit line. Reddit limits home connections even at a link a day, so its links are treated gently:

- while Reddit is paused (it said "too many requests"), links wait in the line instead of failing, even hours;
- after the pause they go one at a time, SPACING_S apart, so a backlog never trips a new block;
- friends can't flood it: the same link twice isn't queued again, and each friend has PER_FRIEND waiting at most.

Friends never see the pause itself, only "it'll arrive around …". The boss sees it in /status and /perf."""
from __future__ import annotations

import time
from typing import Callable

SITE = "reddit"
SPACING_S = 120      # between two Reddit downloads
PER_FRIEND = 3       # Reddit links one friend may have waiting
MAX_TRIES = 3        # a link that keeps hitting a Reddit pause gives up after this many tries
KV_LAST = "reddit_last_start"


def same_post(a: str, b: str) -> bool:
    """Two links to the same Reddit post (tracking bits after '?' and a trailing '/' don't count)."""
    def key(u: str) -> str:
        return u.split("?")[0].split("#")[0].rstrip("/").lower()
    return key(a) == key(b)


class RedditLine:
    def __init__(self, sessions, db, clock: Callable[[], float] = time.time):
        self.sessions, self.db, self.clock = sessions, db, clock

    async def _last(self) -> float:
        try:
            return float(await self.db.kv_get(KV_LAST) or 0)
        except ValueError:
            return 0.0

    async def started(self) -> None:
        """A Reddit download begins now (the next one waits SPACING_S)."""
        await self.db.kv_set(KV_LAST, str(self.clock()))

    async def is_ready(self) -> bool:
        if await self.sessions.resting(SITE):
            return False
        return self.clock() - await self._last() >= SPACING_S

    async def wait_s(self, ahead: int) -> float | None:
        """Seconds until a link with `ahead` Reddit links before it should go, or None if it goes now."""
        now = self.clock()
        start = max(now, await self.sessions.resting(SITE) or 0, await self._last() + SPACING_S)
        at = start + ahead * SPACING_S
        return None if at - now < 1 else at - now

    async def admit(self, queue, user_id: int, url: str, is_boss: bool) -> str | None:
        """None = queue it; "already" = this person's same link is waiting; "full" = too many waiting."""
        mine = [j for j in await queue.waiting_jobs_for(user_id, SITE)]
        if any(same_post(j.payload.get("url", ""), url) for j in mine):
            return "already"
        if not is_boss and len(mine) >= PER_FRIEND:
            return "full"
        return None
