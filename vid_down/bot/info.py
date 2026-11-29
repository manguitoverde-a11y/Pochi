"""/info: v1's personal stats card (HTML, deleted after 30 s)."""
from __future__ import annotations

import time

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


def format_info(profile: dict | None, services: dict[str, tuple[int, int]], is_admin: bool) -> str:
    p = profile or {}
    grouped: dict[str, int] = {}
    for site, (ok, _failed) in services.items():
        if site in SKIP:
            continue
        name = NAMES.get(site, site.capitalize())
        grouped[name] = grouped.get(name, 0) + ok
    top = sorted(((n, c) for n, c in grouped.items() if c > 0), key=lambda x: x[1], reverse=True)[:3]
    services_txt = "\n".join(f"  🔹 {n}: {c}" for n, c in top) or "  🔹 No services used yet"
    return (
        "📊 <b>User Statistics</b>\n\n"
        f"👤 <b>Account Type:</b> {'Admin' if is_admin else 'Friend'}\n"
        f"🕓 <b>First Seen:</b> {_when(p.get('first_seen'))}\n"
        f"🕒 <b>Last Interaction:</b> {_when(p.get('last_seen'))}\n\n"
        f"📦 <b>Total Downloads:</b> {p.get('downloads') or 0}\n"
        f"🎞️ <b>Videos Sent:</b> {p.get('videos') or 0}\n"
        f"🖼️ <b>Images Sent:</b> {p.get('images') or 0}\n"
        f"💾 <b>Total Downloaded:</b> {format_storage(p.get('bytes') or 0)}\n\n"
        f"🌟 <b>Top Services:</b>\n{services_txt}"
    )
