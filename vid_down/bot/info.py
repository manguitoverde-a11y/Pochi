"""/info: v1's personal stats card (HTML, deleted after 30 s)."""
from __future__ import annotations

import html
import time
import unicodedata

from ..core.errors import SITE_DISPLAY

INFO_TTL_S = 30
# v1 grouped "universal" and the NSFW sites as "Other"; edits (/trim, /convert) aren't a service.
SKIP = {"local"}
NAMES = {**SITE_DISPLAY, "twitter": "Twitter (X)", "twitch_clips": "Twitch", "generic": "Other", "erome": "Other"}


def format_storage(nbytes: float) -> str:
    mb = nbytes / 1e6
    if mb >= 1_000_000:
        return f"{mb / 1_000_000:.2f} TB"
    if mb >= 1_000:
        return f"{mb / 1_000:.2f} GB"
    return f"{mb:.2f} MB"


def _when(ts: float | None) -> str:
    return time.strftime("%Y-%m-%d %H:%M", time.localtime(ts)) if ts else "N/A"


def format_info(profile: dict | None, services: dict[str, tuple[int, int]], is_admin: bool,
                who: str | None = None) -> str:
    p = profile or {}
    grouped: dict[str, int] = {}
    for site, (ok, _failed) in services.items():
        if site in SKIP:
            continue
        name = NAMES.get(site, site.capitalize())
        grouped[name] = grouped.get(name, 0) + ok
    top = sorted(((n, c) for n, c in grouped.items() if c > 0), key=lambda x: x[1], reverse=True)[:3]
    services_txt = "\n".join(f"  🔹 {n}: {c}" for n, c in top) or "  🔹 No services used yet"
    title = f"📊 <b>Stats for {html.escape(who)}</b>" if who else "📊 <b>User Statistics</b>"
    return (
        f"{title}\n\n"
        f"👤 <b>Account Type:</b> {'Admin' if is_admin else 'Friend'}\n"
        f"🕓 <b>First Seen:</b> {_when(p.get('first_seen'))}\n"
        f"🕒 <b>Last Interaction:</b> {_when(p.get('last_seen'))}\n\n"
        f"📦 <b>Total Downloads:</b> {p.get('downloads') or 0}\n"
        f"🎞️ <b>Videos Sent:</b> {p.get('videos') or 0}\n"
        f"🖼️ <b>Images Sent:</b> {p.get('images') or 0}\n"
        f"💾 <b>Total Downloaded:</b> {format_storage(p.get('bytes') or 0)}\n\n"
        f"🌟 <b>Top Services:</b>\n{services_txt}"
    )


# --- the boss looking at someone else's card --------------------------------------------------------
def people(admin_id: int, config_ids: set[int], added: dict[int, str], names: dict[int, str]) -> list[tuple[int, str]]:
    """Everyone who can use the bot except the boss: added people first, then the config file's."""
    out = [(uid, name or names.get(uid) or str(uid)) for uid, name in added.items() if uid != admin_id]
    seen = {uid for uid, _ in out}
    out += [(uid, names.get(uid) or str(uid)) for uid in sorted(config_ids) if uid != admin_id and uid not in seen]
    return out


def _plain(s: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", s.casefold()) if not unicodedata.combining(c))


def find_people(everyone: list[tuple[int, str]], query: str) -> list[tuple[int, str]]:
    q = query.strip()
    if q.isdigit():
        return [p for p in everyone if p[0] == int(q)]
    q = _plain(q)
    return [p for p in everyone if q and q in _plain(p[1])]


def people_buttons(everyone: list[tuple[int, str]]) -> list[list[tuple[str, str]]]:
    buttons = [(f"📊 {name}", f"info:{uid}") for uid, name in everyone]
    return [buttons[i:i + 2] for i in range(0, len(buttons), 2)]
