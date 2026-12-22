"""/info: v1's personal stats card (HTML, deleted after 30 s)."""
from __future__ import annotations

import html
import time
import unicodedata

from ..core.errors import SITE_DISPLAY
from ..text import messages as M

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
    return time.strftime("%b %d, %Y · %H:%M", time.localtime(ts)) if ts else M.INFO_NEVER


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
    services_txt = "\n".join(f"  🔹 {n}: {c}" for n, c in top) or f"  🔹 {M.INFO_NONE}"
    title = M.INFO_TITLE_WHO.format(who=html.escape(who)) if who else M.INFO_TITLE
    role = M.INFO_BOSS if is_admin else M.INFO_FRIEND
    return (
        f"{title}\n\n"
        f"{(M.INFO_ROLE_WHO if who else M.INFO_ROLE).format(role=role)}\n"
        f"{M.INFO_FIRST.format(when=_when(p.get('first_seen')))}\n"
        f"{M.INFO_LAST.format(when=_when(p.get('last_seen')))}\n\n"
        f"{M.INFO_DOWNLOADS.format(n=p.get('downloads') or 0)}\n"
        f"{M.INFO_VIDEOS.format(n=p.get('videos') or 0)}\n"
        f"{M.INFO_IMAGES.format(n=p.get('images') or 0)}\n"
        f"{M.INFO_BYTES.format(size=format_storage(p.get('bytes') or 0))}\n\n"
        f"{M.INFO_TOP}\n{services_txt}"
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
