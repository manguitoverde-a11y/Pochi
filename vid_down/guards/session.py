"""Per-site session state (needs_cookies) and signal detection in tool output."""
from __future__ import annotations

import re
import time
from typing import Callable

from ..storage.db import Database

_IG_DEAD = ("login_required", "challenge_required", "checkpoint", "/accounts/login", "redirect to login",
            "login page", "please log in")
_X_DEAD = ("login required", "could not authenticate", "authorization required", "requires authentication",
           "bad guest token")
_RATE = ("too many requests", "please wait a few minutes", "rate limit", "ratelimit", "rate-limit")
_RATE_CODE = re.compile(r"(?<![\w/.-])429(?![\w/.-])")


def detect_session_death(site: str, text: str) -> bool:
    t = text.lower()
    if site == "instagram":
        return any(s in t for s in _IG_DEAD)
    if site == "x":
        if any(s in t for s in _X_DEAD):
            return True
        return bool(re.search(r"\b40[13]\b", t)) and ("auth" in t or "login" in t)
    return False


def detect_rate_limit(text: str) -> bool:
    t = text.lower()
    return any(s in t for s in _RATE) or bool(_RATE_CODE.search(t))


class SessionState:
    def __init__(self, db: Database, clock: Callable[[], float] = time.time):
        self.db = db
        self.clock = clock

    async def needs_cookies(self, site: str) -> bool:
        return (await self.db.site_state_get(site)).needs_cookies

    async def mark_needs_cookies(self, site: str) -> bool:
        st = await self.db.site_state_get(site)
        if st.needs_cookies:
            return False
        st.needs_cookies = True
        await self.db.site_state_put(st)
        return True

    async def clear(self, site: str) -> None:
        st = await self.db.site_state_get(site)
        st.needs_cookies = False
        await self.db.site_state_put(st)
