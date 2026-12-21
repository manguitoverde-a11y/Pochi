"""/live, plans B and C, for sites streamlink has no plugin for (cam sites and others). B: yt-dlp finds the stream's
address. C (the V1 way): the address is read from the page itself. Either way ffmpeg records it for the time asked.
Experimental: these sites change often."""
from __future__ import annotations

import asyncio
import contextlib
import json
import logging
import math
import time
from pathlib import Path

from ..core.errors import InvalidInput, ToolFailed, Unsupported
from ..text import messages as M
from ..sources.sniff import find_media
from .streamlink import STARTUP_S, TARGET_HEIGHT, LiveRecording

log = logging.getLogger(__name__)

PROTOCOLS = "http,https,tls,tcp,crypto"   # network only: a stream's playlist can never open files on the Pi
PAGE_MAX_BYTES = 3_000_000   # the page scan reads at most this much of a page
_OFFLINE = ("offline", "not currently live", "not live", "is private", "away")


def _fail(text: str) -> None:
    low = text.lower()
    if "unsupported url" in low:
        raise Unsupported("yt-dlp: unsupported url")
    if any(s in low for s in _OFFLINE):
        raise InvalidInput(M.NOT_LIVE)
    raise ToolFailed("yt-dlp", text[-300:])


def pick_format(info: dict) -> dict:
    """The highest up to 720p, else the smallest above, else yt-dlp's best (it lists them worst to best)."""
    formats = [f for f in info.get("formats") or [] if f.get("url") and f.get("vcodec") != "none"]
    if not formats:
        return info
    sized = [f for f in formats if f.get("height")]
    fit = [f for f in sized if f["height"] <= TARGET_HEIGHT]
    if fit:
        return max(fit, key=lambda f: f["height"])
    if sized:
        return min(sized, key=lambda f: f["height"])
    return formats[-1]


def ffmpeg_argv(stream: str, headers: dict, out: Path, seconds: int) -> list[str]:
    argv = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-protocol_whitelist", PROTOCOLS]
    if headers:
        argv += ["-headers", "".join(f"{k}: {v}\r\n" for k, v in headers.items())]
    return argv + ["-i", stream, "-t", str(int(seconds)), "-c", "copy", "-f", "mpegts", str(out)]


async def record_live_ytdlp(runner, url: str, workdir: Path, seconds: int, stop: asyncio.Event | None = None,
                            check=None) -> LiveRecording:
    """check: async callable that refuses stream addresses on private networks (like the link itself)."""
    listing = await runner.run(["yt-dlp", "-J", "--no-playlist", "--no-warnings", url], timeout=60,
                               stage="downloading", cwd=workdir)
    if listing.returncode != 0:
        _fail((listing.stderr or "") + (listing.stdout or ""))
    try:
        info = json.loads(listing.stdout or "{}")
    except json.JSONDecodeError:
        raise ToolFailed("yt-dlp", "unreadable answer") from None
    if not info.get("is_live"):
        raise InvalidInput(M.NOT_LIVE)
    fmt = pick_format(info)
    stream = fmt.get("url") or ""
    if not stream:
        raise ToolFailed("yt-dlp", "no stream address")
    if check is not None:
        await check(stream)
    log.info("Live stream found by yt-dlp: recording %sp", fmt.get("height") or "?")
    headers = fmt.get("http_headers") or info.get("http_headers") or {}
    return await _record(runner, stream, headers, workdir, seconds, stop,
                         info.get("uploader") or info.get("channel") or None, info.get("title") or None)


async def record_from_page(runner, http, url: str, workdir: Path, seconds: int, stop: asyncio.Event | None = None,
                           check=None) -> LiveRecording | None:
    """Plan C, the V1 way: read the page and record the first .m3u8 stream written in it. None if there's none."""
    try:
        page = await http.get_text(url, timeout=15, max_bytes=PAGE_MAX_BYTES)
    except Exception as e:
        log.info("Live page scan: couldn't read the page (%s)", type(e).__name__)
        return None
    streams = [u for u in find_media(page, url, limit=10) if ".m3u8" in u.lower()]
    if not streams:
        log.info("Live page scan: no stream address in the page")
        return None
    log.info("Live page scan: found %d stream address(es), recording the first", len(streams))
    if check is not None:
        await check(streams[0])
    return await _record(runner, streams[0], {"Referer": url}, workdir, seconds, stop, None, None)


async def _record(runner, stream: str, headers: dict, workdir: Path, seconds: int, stop, author, title) -> LiveRecording:
    """ffmpeg copies the stream for the time asked. ⏹ Stop and send keeps what's there."""
    out = workdir / "live.ts"

    def kept(max_seconds: float) -> LiveRecording:
        if not out.exists() or out.stat().st_size == 0:
            raise InvalidInput(M.STOPPED_EMPTY)
        return LiveRecording(out, author, title, max_seconds)

    t0 = time.monotonic()
    task = asyncio.ensure_future(runner.run(ffmpeg_argv(stream, headers, out, seconds), timeout=seconds + STARTUP_S,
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
    r = await task
    if not out.exists() or out.stat().st_size == 0:
        if r.returncode != 0:
            log.info("ffmpeg could not record the stream: %s", (r.stderr or "")[-200:].strip())
        raise InvalidInput(M.NOT_LIVE)
    return LiveRecording(out, author, title, seconds)
