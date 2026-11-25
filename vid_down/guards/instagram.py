"""Instagram guard: pacing, daily budget, cooldown, session state (spec §8)."""
from __future__ import annotations

import asyncio
import logging
import random
import time
from dataclasses import dataclass
from typing import Callable, Literal
from urllib.parse import urlsplit, urlunsplit

from ..config import Settings
from ..core.errors import SessionExpired, SiteCoolingDown
from ..storage.db import Database
from .session import SessionState, detect_rate_limit, detect_session_death

log = logging.getLogger(__name__)

SITE = "instagram"
DAY = 24 * 3600


@dataclass
class IgStatus:
    state: Literal["ok", "waiting", "cooling", "budget", "needs_cookies"]
    until: float | None
    used_today: int


class InstagramGuard:
    def __init__(self, db: Database, sessions: SessionState, settings: Settings,
                 clock: Callable[[], float] = time.time, rng: random.Random | None = None):
        self.db, self.sessions, self.settings = db, sessions, settings
        self.clock = clock
        self.rng = rng or random.Random()
        self._lock = asyncio.Lock()

    async def status(self) -> IgStatus:
        now = self.clock()
        st = await self.db.site_state_get(SITE)
        used = await self.db.budget_since(SITE, now - DAY)
        if st.needs_cookies:
            return IgStatus("needs_cookies", None, len(used))
        if st.cooldown_until > now:
            return IgStatus("cooling", st.cooldown_until, len(used))
        if len(used) >= self.settings.ig_daily_budget:
            return IgStatus("budget", used[0] + DAY, len(used))
        if st.next_ok_at > now:
            return IgStatus("waiting", st.next_ok_at, len(used))
        return IgStatus("ok", None, len(used))

    async def is_ready(self) -> bool:
        return (await self.status()).state != "waiting"

    def _raise_for(self, s: IgStatus) -> None:
        if s.state == "needs_cookies":
            raise SessionExpired(SITE)
        if s.state in ("cooling", "budget"):
            raise SiteCoolingDown(SITE, s.until or self.clock(), self.clock())

    async def begin_job(self) -> None:
        async with self._lock:
            s = await self.status()
            self._raise_for(s)
            now = self.clock()
            await self.db.budget_add(SITE, now)
            st = await self.db.site_state_get(SITE)
            st.last_request_at = now
            await self.db.site_state_put(st)

    async def end_request(self) -> None:
        st = await self.db.site_state_get(SITE)
        st.next_ok_at = self.clock() + self.rng.uniform(self.settings.ig_min_gap_s, self.settings.ig_max_gap_s)
        await self.db.site_state_put(st)

    async def inspect(self, text: str) -> None:
        if detect_session_death(SITE, text):
            changed = await self.sessions.mark_needs_cookies(SITE)
            log.warning("instagram session looks dead; pausing instagram")
            raise SessionExpired(SITE, first_detection=changed)
        if detect_rate_limit(text):
            now = self.clock()
            st = await self.db.site_state_get(SITE)
            st.strikes = 1 if now - st.last_strike_at > DAY else st.strikes + 1
            st.last_strike_at = now
            base = self.rng.uniform(self.settings.ig_cooldown_min_s, self.settings.ig_cooldown_max_s)
            st.cooldown_until = now + min(base * 2 ** (st.strikes - 1), self.settings.ig_cooldown_cap_s)
            await self.db.site_state_put(st)
            log.warning("instagram rate-limit signal; cooling down until %.0f (strike %d)",
                        st.cooldown_until, st.strikes)
            raise SiteCoolingDown(SITE, st.cooldown_until, now)

    async def estimated_wait(self) -> float | None:
        s = await self.status()
        return max(0.0, s.until - self.clock()) if s.state == "waiting" and s.until else None

    async def resolve_share(self, url: str, http) -> str:
        s = await self.status()
        self._raise_for(s)
        if s.state == "waiting" and s.until:
            await asyncio.sleep(max(0.0, s.until - self.clock()))
        try:
            final = await http.final_url(url, headers={"User-Agent": self.settings.ig_user_agent},
                                         cookie_file=self.settings.ig_cookies, timeout=20)
        finally:
            await self.end_request()
        if detect_session_death(SITE, final):  # redirected to the login page: session is dead
            changed = await self.sessions.mark_needs_cookies(SITE)
            raise SessionExpired(SITE, first_detection=changed)
        p = urlsplit(final)
        return urlunsplit((p.scheme, p.netloc, p.path, "", ""))
