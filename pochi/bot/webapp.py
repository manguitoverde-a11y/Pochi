"""⚙️ The settings screen, the parts that don't need Telegram.

The screen is a static page (webapp/index.html) published on GitHub Pages: it holds no data. Pochi opens it
with the person's current settings packed into the link (?s=…); Save sends the new choices back through
Telegram (WebApp.sendData), and they arrive here as a normal message from that person, so they can only
ever change their own settings. The 👑 Boss part is only in the boss's link, and only the boss's saves are
allowed to touch it."""
from __future__ import annotations

import base64
import json

from .prefs import DEFAULTS

SPOILER_MODES = ("off", "always", "ask")
BOOL_KEYS = ("concierge", "tiktok_music", "delete_link", "milestones")
IG_RANGE = (5, 200)


async def state_for(prefs, user_id: int) -> dict:
    """Their switches as the page shows them."""
    values = await prefs.all(user_id)
    return {"spoiler": await prefs.spoiler_mode(user_id), "concierge": await prefs.persona(user_id) == "normal",
            **{k: bool(values.get(k, DEFAULTS[k])) for k in ("tiktok_music", "delete_link", "milestones")}}


def link(base: str, mine: dict, boss: dict | None = None) -> str:
    state = {"mine": mine, **({"boss": boss} if boss is not None else {})}
    packed = base64.urlsafe_b64encode(json.dumps(state, separators=(",", ":")).encode()).decode().rstrip("=")
    return f"{base}?s={packed}"


def parse_save(data: str) -> dict:
    """What the page sent, checked key by key. Anything unexpected → ValueError (nothing is applied)."""
    try:
        msg = json.loads(data)
    except (TypeError, ValueError):
        raise ValueError("not JSON") from None
    if not isinstance(msg, dict) or msg.get("v") != 1:
        raise ValueError("unknown format")
    out: dict = {"v": 1}
    mine = msg.get("mine")
    if mine is not None:
        if not isinstance(mine, dict) or set(mine) - {"spoiler", *BOOL_KEYS}:
            raise ValueError("unknown setting")
        if "spoiler" in mine and mine["spoiler"] not in SPOILER_MODES:
            raise ValueError("bad spoiler")
        if any(not isinstance(mine[k], bool) for k in BOOL_KEYS if k in mine):
            raise ValueError("bad switch")
        out["mine"] = mine
    boss = msg.get("boss")
    if boss is not None:
        if not isinstance(boss, dict) or set(boss) - {"ig_budget", "big", "ai"}:
            raise ValueError("unknown boss setting")
        ig = boss.get("ig_budget")
        if ig is not None and (not isinstance(ig, int) or isinstance(ig, bool) or not IG_RANGE[0] <= ig <= IG_RANGE[1]):
            raise ValueError("bad Instagram limit")
        if any(not isinstance(boss[k], bool) for k in ("big", "ai") if k in boss):
            raise ValueError("bad boss switch")
        out["boss"] = boss
    return out


async def apply_mine(prefs, user_id: int, mine: dict) -> list[str]:
    """Their part of a save. Returns what actually changed."""
    changed = []
    if "spoiler" in mine and await prefs.spoiler_mode(user_id) != mine["spoiler"]:
        await prefs.db.pref_set(user_id, "spoiler", {"off": "0", "always": "1", "ask": "ask"}[mine["spoiler"]])
        changed.append("spoiler")
    if "concierge" in mine and (await prefs.persona(user_id) == "normal") != mine["concierge"]:
        await prefs.db.pref_set(user_id, "persona", "normal" if mine["concierge"] else "pochi")
        changed.append("concierge")
    for key in ("tiktok_music", "delete_link", "milestones"):
        if key in mine and await prefs.get(user_id, key) != mine[key]:
            await prefs.db.pref_set(user_id, key, "1" if mine[key] else "0")
            changed.append(key)
    return changed
