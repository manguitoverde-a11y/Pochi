"""/live: record a few minutes of a live stream (Twitch, YouTube live, Kick, ...) with streamlink."""
from __future__ import annotations

import json
import logging
import re
from pathlib import Path
from urllib.parse import urlparse

from ..core.errors import InvalidInput, ToolFailed, Unsupported
from ..text import messages as M
from .runner import resolve_binary

log = logging.getLogger(__name__)

TARGET_HEIGHT, MIN_HEIGHT = 720, 360   # best quality up to 720p; below 360p isn't worth watching
MAX_SECONDS = 210                   # 3:30
STARTUP_S = 120                     # finding the stream, ads, the last segment


_QUALITY = re.compile(r"^(\d+)p(\d+)?$")


def pick_quality(names) -> str:
    """The stream's own qualities -> the one to record: the highest up to 720p (30 fps before 60 at the same
    height), else the smallest above 720p, else whatever streamlink calls 'best'."""
    sizes = []
    for name in names:
        m = _QUALITY.match(name)
        if m:
            sizes.append((int(m.group(1)), int(m.group(2) or 30), name))
    fit = [q for q in sizes if MIN_HEIGHT <= q[0] <= TARGET_HEIGHT]
    if fit:
        return max(fit, key=lambda q: (q[0], -q[1]))[2]
    above = [q for q in sizes if q[0] > TARGET_HEIGHT]
    if above:
        return min(above, key=lambda q: (q[0], q[1]))[2]
    return "best"


def live_argv(exe: str, url: str, out: Path, seconds: int, quality: str) -> list[str]:
    return [exe, "--stream-segmented-duration", str(int(seconds)), "--force", "-o", str(out), url, quality]


def _raise_for(text: str) -> None:
    if "No plugin can handle URL" in text:
        raise Unsupported("streamlink: no plugin")
    if "No playable streams found" in text:
        raise InvalidInput(M.NOT_LIVE)


async def record_live(runner, url: str, workdir: Path, seconds: int) -> Path:
    exe = resolve_binary("streamlink")
    listing = await runner.run([exe, "--json", url], timeout=60, stage="downloading", cwd=workdir)
    try:
        data = json.loads(listing.stdout or "{}")
    except json.JSONDecodeError:
        data = {}
    _raise_for(str(data.get("error", "")) + (listing.stderr or ""))
    if listing.returncode != 0:
        raise ToolFailed("streamlink", listing.tail())
    quality = pick_quality((data.get("streams") or {}).keys())
    log.info("Live stream qualities: %s -> recording %s", ", ".join(data.get("streams") or {}) or "?", quality)
    out = workdir / "live.ts"
    r = await runner.run(live_argv(exe, url, out, seconds, quality),
                         timeout=seconds + STARTUP_S, stage="downloading", cwd=workdir)
    _raise_for((r.stderr or "") + (r.stdout or ""))
    if r.returncode != 0:
        raise ToolFailed("streamlink", r.tail())
    if not out.exists() or out.stat().st_size == 0:
        raise InvalidInput(M.NOT_LIVE)
    return out


_HOSTS = {"twitch.tv": "Twitch", "youtube.com": "YouTube", "youtu.be": "YouTube", "kick.com": "Kick",
          "tiktok.com": "TikTok", "facebook.com": "Facebook", "x.com": "X", "twitter.com": "X"}


def live_caption(url: str) -> str:
    """'🔴 Twitch live' - short, and without the link."""
    host = (urlparse(url).hostname or "").lower().removeprefix("www.").removeprefix("m.")
    name = next((v for k, v in _HOSTS.items() if host == k or host.endswith("." + k)), None)
    return f"🔴 {name} live" if name else "🔴 Live"


_NOT_CHANNELS = {"videos", "directory", "settings", "search", "downloads", "p", "jobs", "login", "signup",
                 "categories", "browse", "following"}


def is_live_channel(url: str) -> bool:
    """twitch.tv/<name>, kick.com/<name> or tiktok.com/@<name>/live: a live page, which only /live can record."""
    u = urlparse(url)
    host = (u.hostname or "").lower().removeprefix("www.").removeprefix("m.")
    parts = [p for p in u.path.split("/") if p]
    if host == "tiktok.com":   # tiktok.com/@name/live
        return len(parts) == 2 and parts[0].startswith("@") and parts[1].lower() == "live"
    return host in ("twitch.tv", "kick.com") and len(parts) == 1 and parts[0].lower() not in _NOT_CHANNELS
