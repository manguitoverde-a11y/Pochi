"""🔴 Discord live alerts (no discord.py here): which channels, one alert per stream, the alert line."""
from __future__ import annotations

import json
import re
from urllib.parse import urlsplit

from .giveaways import safe

KV_KEY = "discord_lives"
MAX_PER_SERVER = 25
GAP_S = 600   # offline this long before the next live counts as a new stream

_NAME = re.compile(r"^[A-Za-z0-9_.]{2,40}$")
_TWITCH_NOT = {"directory", "videos", "settings", "p", "search", "downloads", "jobs", "turbo", "subscriptions"}
_KICK_NOT = {"categories", "browse", "following", "search", "terms-of-service", "privacy-policy"}


def channel_of(text: str) -> tuple[str, str, str] | None:
    """(platform, name, the link Pochi checks) for a Twitch, Kick or TikTok channel."""
    text = (text or "").strip()
    if not text.lower().startswith("http"):
        text = "https://" + text
    parts = urlsplit(text)
    host = (parts.hostname or "").lower().removeprefix("www.").removeprefix("m.")
    bits = [b for b in parts.path.split("/") if b]
    if not bits:
        return None
    first = bits[0]
    if host == "twitch.tv" and first.lower() not in _TWITCH_NOT and _NAME.match(first):
        name = first.lower()
        return "Twitch", name, f"https://www.twitch.tv/{name}"
    if host == "kick.com" and first.lower() not in _KICK_NOT and _NAME.match(first):
        name = first.lower()
        return "Kick", name, f"https://kick.com/{name}"
    if host == "tiktok.com" and first.startswith("@") and _NAME.match(first[1:]) and \
            (len(bits) == 1 or bits[1] == "live"):
        name = first[1:].lower()
        return "TikTok", name, f"https://www.tiktok.com/@{name}/live"
    return None


def parse_check(output: str) -> tuple[bool, str | None]:
    """streamlink --json's answer: (live?, title)."""
    try:
        data = json.loads(output or "")
    except ValueError:
        return False, None
    if not isinstance(data, dict) or not data.get("streams"):
        return False, None
    title = (data.get("metadata") or {}).get("title")
    return True, (title or None)


def alert_text(platform: str, name: str, url: str, title: str | None, role_id: int | None) -> str:
    text = f"🔴 **{safe(name)}** is live on {platform}"
    if title:
        text += f"\n> {safe(' '.join(title.split())[:200])}"
    text += f"\n{url}"
    return (f"<@&{role_id}> " if role_id else "") + text


class LiveState:
    """Live or not, per channel link (memory only): an alert when a new stream starts."""

    def __init__(self, gap: float = GAP_S, quiet_first: bool = False):
        self.gap, self.quiet_first = gap, quiet_first
        self._last_live: dict[str, float] = {}
        self._live: dict[str, bool] = {}

    def update(self, url: str, live: bool, now: float) -> bool:
        first = url not in self._live
        was = self._live.get(url, False)
        self._live[url] = live
        if not live:
            return False
        last = self._last_live.get(url)
        self._last_live[url] = now
        if first and self.quiet_first:
            return False   # already going when Pochi started: not a new stream
        return not was and (last is None or now - last > self.gap)


class LiveStore:
    def __init__(self, db):
        self.db = db

    async def _all(self) -> dict:
        try:
            return json.loads(await self.db.kv_get(KV_KEY) or "{}")
        except ValueError:
            return {}

    async def _write(self, data: dict) -> None:
        await self.db.kv_set(KV_KEY, json.dumps(data))

    async def add(self, guild_id: int, url: str, *, channel_id: int, role_id: int | None) -> bool:
        data = await self._all()
        subs = [s for s in data.get(str(guild_id), []) if s["url"] != url]
        if len(subs) >= MAX_PER_SERVER:
            return False
        subs.append({"url": url, "channel": channel_id, "role": role_id})
        data[str(guild_id)] = subs
        await self._write(data)
        return True

    async def remove(self, guild_id: int, url: str) -> bool:
        data = await self._all()
        subs = data.get(str(guild_id), [])
        keep = [s for s in subs if s["url"] != url]
        data[str(guild_id)] = keep
        await self._write(data)
        return len(keep) != len(subs)

    async def list(self, guild_id: int) -> list[dict]:
        return list((await self._all()).get(str(guild_id), []))

    async def all_urls(self) -> list[str]:
        return sorted({s["url"] for subs in (await self._all()).values() for s in subs})

    async def watchers(self, url: str) -> list[tuple[int, dict]]:
        return [(int(g), s) for g, subs in sorted((await self._all()).items()) for s in subs if s["url"] == url]
