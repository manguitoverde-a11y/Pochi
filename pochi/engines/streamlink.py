"""/live: record a few minutes of a live stream (Twitch, YouTube live, Kick, ...) with streamlink."""
from __future__ import annotations

import asyncio
import contextlib
import json
import math
import time
from dataclasses import dataclass
import logging
import re
from pathlib import Path
from urllib.parse import urlparse

from ..core.errors import InvalidInput, TimedOut, ToolFailed, Unsupported
from ..text import messages as M
from ..text.captions import caption_for_url
from .runner import resolve_binary

log = logging.getLogger(__name__)


@dataclass
class LiveRecording:
    path: Path
    author: str | None = None   # the streamer, as the site names them
    title: str | None = None    # the stream's title
    max_seconds: float = 0      # the longest it can be (what we asked for, plus the start-up on continuous streams)

TARGET_HEIGHT, MIN_HEIGHT = 720, 360   # best quality up to 720p; below 360p isn't worth watching
MAX_SECONDS = 210                   # 3:30
STARTUP_S = 120                     # finding the stream, ads, the last segment
CONTINUOUS_STARTUP_S = 20           # TikTok-style streams: connecting takes a few seconds
TIKTOK_ORDER = ("hd", "sd", "origin", "uhd", "ld")   # h264_hd is about 720p; H.265 would need slow converting


_QUALITY = re.compile(r"^(\d+)p(\d+)?$")


def is_continuous(names) -> bool:
    """TikTok-style qualities (h264_hd, h265_sd...) are one continuous stream: streamlink can't stop it by
    itself after a set time (that only works on chunked streams like Twitch's 720p60, 480p...)."""
    return not any(_QUALITY.match(n) for n in names) and any(n.startswith(("h264_", "h265_")) for n in names)


def pick_quality(names) -> str:
    """The stream's own qualities -> the one to record: the highest up to 720p (30 fps before 60 at the same
    height), else the smallest above 720p, else whatever streamlink calls 'best'. TikTok: its H.264 version."""
    names = list(names)
    h264 = {n.removeprefix("h264_"): n for n in names if n.startswith("h264_") and n != "h264_ao"}
    for level in TIKTOK_ORDER:
        if level in h264:
            return h264[level]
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


async def record_live(runner, url: str, workdir: Path, seconds: int,
                      stop: asyncio.Event | None = None) -> LiveRecording:
    """stop: set it to end the recording early (⏹ Stop and send) and keep what was recorded."""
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
    meta = data.get("metadata") or {}
    continuous = is_continuous((data.get("streams") or {}).keys())
    limit = seconds + (CONTINUOUS_STARTUP_S if continuous else STARTUP_S)

    def kept(max_seconds: float) -> LiveRecording:
        if not out.exists() or out.stat().st_size == 0:
            raise InvalidInput(M.STOPPED_EMPTY)
        return LiveRecording(out, meta.get("author") or None, meta.get("title") or None, max_seconds)

    t0 = time.monotonic()
    task = asyncio.ensure_future(runner.run(live_argv(exe, url, out, seconds, quality), timeout=limit,
                                            stage="downloading", cwd=workdir))
    if stop is not None:
        stopper = asyncio.ensure_future(stop.wait())
        await asyncio.wait({task, stopper}, return_when=asyncio.FIRST_COMPLETED)
        stopper.cancel()
        if stop.is_set() and not task.done():   # ⏹ Stop and send: end it now and keep what's there
            task.cancel()
            with contextlib.suppress(asyncio.CancelledError, Exception):
                await task
            log.info("Recording stopped by the person after %.0f s", time.monotonic() - t0)
            return kept(math.ceil(time.monotonic() - t0) + 2)
    try:
        r = await task
    except TimedOut:
        if not continuous or not out.exists() or out.stat().st_size == 0:
            raise
        log.info("Stopped the continuous stream after %d s", limit)   # streamlink won't stop it by itself
        return kept(limit)
    _raise_for((r.stderr or "") + (r.stdout or ""))
    if r.returncode != 0:
        raise ToolFailed("streamlink", r.tail())
    if not out.exists() or out.stat().st_size == 0:
        raise InvalidInput(M.NOT_LIVE)
    return LiveRecording(out, meta.get("author") or None, meta.get("title") or None,
                         seconds + (CONTINUOUS_STARTUP_S if continuous else 0))


def _name_in_link(url: str) -> str | None:
    """twitch.tv/<name>, kick.com/<name>, tiktok.com/@<name>/live, youtube.com/@<name>/live."""
    parts = [p for p in urlparse(url).path.split("/") if p]
    if not parts:
        return None
    first = parts[0]
    if first.startswith("@"):
        return first[1:]
    return first if len(parts) == 1 and first.lower() not in _NOT_CHANNELS else None


def live_caption(url: str, author: str | None = None, title: str | None = None) -> str:
    """🟪 <b>streamer</b> • LIVE, then the stream's title. Never the link. The name in the link (twitch.tv/woojungx4)
    comes first; the display name only when the link has none (youtube.com/live/abc)."""
    return caption_for_url(url, who=_name_in_link(url) or author, text=title, badge="LIVE")   # the link's name first


_NOT_CHANNELS = {"videos", "directory", "settings", "search", "downloads", "p", "jobs", "login", "signup",
                 "categories", "browse", "following"}


CAM_SITES = ("chaturbate.com", "stripchat.com", "bongacams.com", "cam4.com", "camsoda.com")


def is_cam_site(url: str) -> bool:
    """Cam sites only have live streams: a plain link can never work, only /live (with yt-dlp, see live_ytdlp)."""
    host = (urlparse(url).hostname or "").lower()
    return any(host == d or host.endswith("." + d) for d in CAM_SITES)


def is_live_channel(url: str) -> bool:
    """twitch.tv/<name>, kick.com/<name> or tiktok.com/@<name>/live: a live page, which only /live can record."""
    u = urlparse(url)
    host = (u.hostname or "").lower().removeprefix("www.").removeprefix("m.")
    parts = [p for p in u.path.split("/") if p]
    if host == "tiktok.com":   # tiktok.com/@name/live
        return len(parts) == 2 and parts[0].startswith("@") and parts[1].lower() == "live"
    return host in ("twitch.tv", "kick.com") and len(parts) == 1 and parts[0].lower() not in _NOT_CHANNELS
