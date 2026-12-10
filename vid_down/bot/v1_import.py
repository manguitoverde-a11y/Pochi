"""Read the old bot's per-person stats.json so the boss can carry those numbers into /info."""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import datetime

SITE = {"twitter": "x", "universal": "generic", "twitch": "twitch_clips"}   # v1 name -> v2 name
MAX_BYTES = 5 * 1024 * 1024


class V1ImportError(Exception):
    def __init__(self, message: str):
        super().__init__(message)
        self.message = message


@dataclass
class V1Stats:
    user_id: int
    name: str
    requests: int = 0
    downloads: int = 0
    videos: int = 0
    images: int = 0
    bytes: int = 0
    first_seen: float | None = None
    last_seen: float | None = None
    services: dict[str, int] = field(default_factory=dict)


def _when(value) -> float | None:
    if not value:
        return None
    try:   # v1 wrote local time without a zone
        return datetime.fromisoformat(str(value)).replace(microsecond=0).timestamp()
    except ValueError:
        return None


def _count(d: dict, key: str) -> int:
    v = d.get(key) or 0
    if isinstance(v, bool) or not isinstance(v, (int, float)) or v < 0:
        raise V1ImportError(f"\"{key}\" should be a number in this file.")
    return int(v)


def _one(d) -> V1Stats:
    if not isinstance(d, dict) or not isinstance(d.get("user_id"), int):
        raise V1ImportError("This doesn't look like a v1 stats file (no \"user_id\").")
    name = " ".join(p for p in (d.get("first_name"), d.get("last_name")) if p) or d.get("username") or str(d["user_id"])
    services = {}
    for site, n in (d.get("services") or {}).items():
        n = _count(d.get("services"), site)
        if n:
            key = SITE.get(site, site)
            services[key] = services.get(key, 0) + n
    mb = d.get("total_downloaded_mb") or 0
    if not isinstance(mb, (int, float)) or mb < 0:
        raise V1ImportError("\"total_downloaded_mb\" should be a number in this file.")
    return V1Stats(user_id=d["user_id"], name=name, requests=_count(d, "request_count"),
                   downloads=_count(d, "downloads_done"), videos=_count(d, "videos_downloaded"),
                   images=_count(d, "images_downloaded"), bytes=round(mb * 1_000_000),
                   first_seen=_when(d.get("first_seen")), last_seen=_when(d.get("last_interaction")),
                   services=services)


def parse_v1_stats(data: bytes) -> list[V1Stats]:
    """One person's stats.json, or a list of them."""
    try:
        obj = json.loads(data.decode("utf-8-sig"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        raise V1ImportError("That file isn't valid JSON.") from None
    items = obj if isinstance(obj, list) else [obj]
    if not items:
        raise V1ImportError("This doesn't look like a v1 stats file (no \"user_id\").")
    return [_one(d) for d in items]


def import_summary(people: list[V1Stats], allowed) -> str:
    from .info import format_storage
    lines = []
    for s in people:
        lines.append(f"✅ Imported old stats for {s.name}: {s.downloads:,} downloads ({format_storage(s.bytes)}).")
        if not allowed(s.user_id):
            lines.append(f"   {s.name} can't use the bot yet. Share their contact or send /adduser {s.user_id}.")
    lines.append("They're added to the new numbers in /info. Sending the same file again won't count them twice.")
    return "\n".join(lines)
