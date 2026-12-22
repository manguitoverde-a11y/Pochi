"""💕 Gathers what Pochi knows when a link arrives (last visit, streak, name setting, repeated link) and asks
text/moments.py for a moment line. The streak keeps counting for everyone, whatever their voice."""
from __future__ import annotations

import datetime as dt
import json
import random

from ..text import messages as M
from ..text import moments as MO

CR = dt.timezone(dt.timedelta(hours=-6))   # Costa Rica: no daylight saving
STREAK_KV = "streaks"


def _day(ts: float) -> dt.date:
    return dt.datetime.fromtimestamp(ts, CR).date()


async def track_streak(db, user_id: int, now: float) -> tuple[int, bool]:
    """(days in a row with a link, True if today just counted). Only the day and a number are kept."""
    data = json.loads(await db.kv_get(STREAK_KV) or "{}")
    today = _day(now)
    last, n, *best = data.get(str(user_id), (None, 0))
    best = max(best[0] if best else 0, n)   # 🎁 the best one, for Wrapped (older entries had only two parts)
    last = dt.date.fromisoformat(last) if last else None
    if last == today:
        return n, False
    n = n + 1 if last == today - dt.timedelta(days=1) else 1
    data[str(user_id)] = (today.isoformat(), n, max(best, n))
    await db.kv_set(STREAK_KV, json.dumps(data))
    return n, True


async def best_streak(db, user_id: int) -> int:
    """🎁 Their longest run of days in a row (counted since streaks started)."""
    entry = json.loads(await db.kv_get(STREAK_KV) or "{}").get(str(user_id))
    if not entry:
        return 0
    return max(entry[1], entry[2] if len(entry) > 2 else 0)


async def moment_for(db, prefs, *, user_id: int, name: str | None, url: str, is_boss: bool, persona: str,
                     now: float, repeated: bool, rng=random) -> str | None:
    """The extra line for Pochi's first reply, or None. Call it before the visit is recorded."""
    profile = await db.user_profile(user_id)
    last_seen = (profile or {}).get("last_seen")
    streak, new = await track_streak(db, user_id, now)
    if persona != "pochi" or M.language != "en":   # 🌐 her moments are written in English only (for now)
        return None
    use_name = await prefs.get(user_id, "use_name") if prefs is not None else True
    return MO.pick(MO.Moment(now=dt.datetime.fromtimestamp(now, CR), name=name, use_name=use_name,
                             last_seen=last_seen, streak=streak, streak_new=new, is_boss=is_boss, url=url,
                             repeated=repeated), rng)
