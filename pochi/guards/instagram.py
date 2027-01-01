"""Instagram guard: pacing, daily budget, cooldown, session state (spec §8)."""
from __future__ import annotations

import asyncio
import datetime as dt
import logging
import random
import time
from dataclasses import dataclass
from typing import Callable, Literal
from urllib.parse import urlsplit, urlunsplit

from ..browsers import ua_for_cookies
from ..config import Settings
from ..core.errors import InstagramResting, SessionExpired, SiteCoolingDown
from ..storage.db import Database
from .session import SessionState, detect_rate_limit, detect_session_death

log = logging.getLogger(__name__)

SITE = "instagram"
DAY = 24 * 3600


BUDGET_KEY = "ig_daily_budget"
CR = dt.timezone(dt.timedelta(hours=-6))   # Costa Rica: no daylight saving
NIGHT_FROM, NIGHT_TO = 2, 6                # 🌙 no Instagram from 2 to 6 am: real people sleep
STRANGER_KEY = "ig_stranger_rest_until"   # cookie-less tries are off until then (Instagram told a stranger to wait)
STRANGER_REST_S = 6 * 3600
LIFT_KEY = "ig_stranger_rest_lifted"      # the one-time clean-up of the rest those tries caused (Dec 2026)
PAUSE_KEY = "ig_paused"             # ⏸️ "boss" or "auto" (a session warning): her account isn't used
STREAK_KEY = "ig_streak"            # ☕ links since the last break, the streak's length, when the last one ran
STREAK_MIN, STREAK_MAX = 8, 12      # links in a row before a coffee break
BREAK_MIN_S, BREAK_MAX_S = 600, 1200  # the break: 10 to 20 minutes
QUIET_RESET_S = 600                 # this long with no Instagram link counts as a break
BUDGET_MIN, BUDGET_MAX = 5, 200


def night_ends(now: float) -> float | None:
    """🌙 During her night rest: when it ends (6 am Costa Rica time). Otherwise None."""
    local = dt.datetime.fromtimestamp(now, CR)
    if NIGHT_FROM <= local.hour < NIGHT_TO:
        return local.replace(hour=NIGHT_TO, minute=0, second=0, microsecond=0).timestamp()
    return None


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
        if len(used) >= await self.daily_budget():
            return IgStatus("budget", used[0] + DAY, len(used))
        morning = night_ends(now)
        if morning or st.next_ok_at > now:
            return IgStatus("waiting", max(morning or 0.0, st.next_ok_at), len(used))
        return IgStatus("ok", None, len(used))

    async def is_ready(self) -> bool:
        """Instagram links wait in line while Instagram rests (pacing, cool-down, daily budget).
        An expired session goes through, so the job fails and the boss is told."""
        return (await self.status()).state not in ("waiting", "cooling", "budget")

    async def daily_budget(self) -> int:
        saved = await self.db.kv_get(BUDGET_KEY)
        return int(saved) if saved and saved.isdigit() else self.settings.ig_daily_budget

    async def set_daily_budget(self, n: int) -> int:
        n = max(BUDGET_MIN, min(BUDGET_MAX, int(n)))
        await self.db.kv_set(BUDGET_KEY, str(n))
        log.info("Instagram daily budget set to %d", n)
        return n

    def _raise_for(self, s: IgStatus) -> None:
        if s.state == "needs_cookies":
            raise SessionExpired(SITE)
        if s.state in ("cooling", "budget"):
            raise SiteCoolingDown(SITE, s.until or self.clock(), self.clock())

    async def account_ready(self) -> bool:
        """Her account can be used right now: not ⏸️ paused and not logged out."""
        return not await self.paused() and not await self.sessions.needs_cookies(SITE)

    async def stranger_until(self) -> float | None:
        """Until when cookie-less tries rest (Instagram told a stranger to wait), or None."""
        try:
            until = float(await self.db.kv_get(STRANGER_KEY) or 0)
        except ValueError:
            return None
        return until if until > self.clock() else None

    async def stranger_ok(self) -> bool:
        """Cookie-less tries are on (Instagram hasn't told a stranger to wait in the last few hours)."""
        try:
            return float(await self.db.kv_get(STRANGER_KEY) or 0) <= self.clock()
        except ValueError:
            return True

    async def stranger_told_to_wait(self) -> None:
        """Instagram told the cookie-less try to wait: no rest for Instagram (her account wasn't used), just
        no stranger tries for a few hours."""
        await self.db.kv_set(STRANGER_KEY, str(self.clock() + STRANGER_REST_S))
        log.info("instagram: cookie-less tries off for a while")

    async def lift_stranger_rest_once(self) -> None:
        """Once, at startup: lift the rest that cookie-less tries wrongly caused (it grew to 12 hours)."""
        if await self.db.kv_get(LIFT_KEY):
            return
        st = await self.db.site_state_get(SITE)
        if st.cooldown_until > self.clock():
            st.cooldown_until = 0.0
            await self.db.site_state_put(st)
            log.info("instagram: lifted the rest caused by cookie-less tries")
        await self.db.kv_set(LIFT_KEY, "1")

    async def paused(self) -> str | None:
        """⏸️ Why her account is paused ("boss" or "auto"), or None."""
        return await self.db.kv_get(PAUSE_KEY) or None

    async def set_paused(self, on: bool, why: str = "boss") -> None:
        await self.db.kv_set(PAUSE_KEY, why if on else "")
        log.info("instagram account use %s (%s)", "paused" if on else "resumed", why)

    async def use_account(self) -> None:
        """Right before a download with her cookies: paused, logged out or out of today's budget stops it here."""
        async with self._lock:
            if await self.paused():
                raise InstagramResting()
            s = await self.status()
            if s.state == "needs_cookies":
                raise SessionExpired(SITE)
            now = self.clock()
            used = await self.db.budget_since(SITE, now - DAY)
            if len(used) >= await self.daily_budget():
                raise SiteCoolingDown(SITE, used[0] + DAY, now)
            await self.db.budget_add(SITE, now)

    async def begin_job(self, account: bool = True) -> None:
        """A link starts. account=False: a try without cookies (doesn't count for the day, works while paused
        or logged out)."""
        async with self._lock:
            s = await self.status()
            if account or s.state != "needs_cookies":
                self._raise_for(s)
            now = self.clock()
            if account:
                await self.db.budget_add(SITE, now)
            st = await self.db.site_state_get(SITE)
            st.last_request_at = now
            await self.db.site_state_put(st)
            await self._count_link(now)

    async def _streak(self) -> tuple[int, int, float]:
        try:
            n, target, last = (await self.db.kv_get(STREAK_KEY) or "").split(":")
            return int(n), int(target), float(last)
        except ValueError:
            return 0, self.rng.randint(STREAK_MIN, STREAK_MAX), 0.0

    async def _count_link(self, now: float) -> None:
        n, target, last = await self._streak()
        if now - last > QUIET_RESET_S:   # she already had a rest
            n, target = 0, self.rng.randint(STREAK_MIN, STREAK_MAX)
        await self.db.kv_set(STREAK_KEY, f"{n + 1}:{target}:{now}")

    async def end_request(self) -> None:
        st = await self.db.site_state_get(SITE)
        now = self.clock()
        gap = self.rng.uniform(self.settings.ig_min_gap_s, self.settings.ig_max_gap_s)
        n, target, _ = await self._streak()
        if n >= target:   # ☕ a coffee break, then a new streak
            gap = max(gap, self.rng.uniform(BREAK_MIN_S, BREAK_MAX_S))
            await self.db.kv_set(STREAK_KEY, f"0:{self.rng.randint(STREAK_MIN, STREAK_MAX)}:{now}")
            log.info("instagram coffee break: %d min", round(gap / 60))
        st.next_ok_at = now + gap
        await self.db.site_state_put(st)

    async def inspect(self, text: str, account: bool = True) -> None:
        """Read what Instagram said. A warning while her account was used pauses the account on the spot."""
        if detect_session_death(SITE, text):
            if account and not await self.paused():
                await self.set_paused(True, "auto")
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

    async def estimated_wait(self, ahead: int = 0) -> float | None:
        """Seconds until a new Instagram link would start: Instagram's rest, plus a pacing gap for every
        Instagram link already in line. None when it can start right away."""
        s = await self.status()
        rest = max(0.0, s.until - self.clock()) if s.state in ("waiting", "cooling", "budget") and s.until else 0.0
        gap = (self.settings.ig_min_gap_s + self.settings.ig_max_gap_s) / 2
        total = rest + ahead * gap
        return total or None

    async def resolve_share(self, url: str, http, cookies=None) -> str:
        """A share link (what the Instagram app copies) → the post it points to. Opened like a stranger first;
        with her account only if Instagram wants a login and the account can be used."""
        s = await self.status()
        if s.state in ("cooling", "budget"):
            self._raise_for(s)
        if s.state == "waiting" and s.until:
            await asyncio.sleep(max(0.0, s.until - self.clock()))
        try:
            log.info("instagram: opening a share link without the account")
            final = await http.final_url(url, headers={"User-Agent": self.settings.ig_user_agent}, timeout=20)
            if detect_session_death(SITE, final) and cookies is not None:
                if await self.paused():
                    raise InstagramResting()
                if await self.sessions.needs_cookies(SITE):
                    raise SessionExpired(SITE)
                log.info("instagram: opening a share link with the account")
                final = await http.final_url(url, headers={"User-Agent": ua_for_cookies(cookies)
                                                           or self.settings.ig_user_agent},
                                             cookie_file=cookies, timeout=20)
                if detect_session_death(SITE, final):   # even her account got the login page: a warning
                    await self.inspect("redirect to login", account=True)
        finally:
            await self.end_request()
        if detect_session_death(SITE, final):   # no cookies at all: only the boss can help
            changed = await self.sessions.mark_needs_cookies(SITE)
            raise SessionExpired(SITE, first_detection=changed)
        p = urlsplit(final)
        return urlunsplit((p.scheme, p.netloc, p.path, "", ""))
