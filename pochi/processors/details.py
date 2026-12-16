"""A video's length, shape and a small preview picture, worked out just before it's sent.

Telegram's own server works these out for small uploads, but Pochi's big-files server doesn't, which
is why big videos showed 0:00 and a black box. Sending them along fixes it for every video."""
from __future__ import annotations

import dataclasses
import logging

from ..core.models import JobContext, MediaItem
from .probe import probe

log = logging.getLogger(__name__)

THUMB_SIDE = 320            # Telegram's limit for a preview: 320 px on the longest side
THUMB_MAX_BYTES = 200_000   # ... and 200 KB


async def add_details(ctx: JobContext, item: MediaItem) -> MediaItem:
    if item.kind != "video":
        return item
    try:
        info = await probe(ctx.runner, item.path, timeout=ctx.settings.timeout_probe_s)
    except Exception as e:
        log.info("Couldn't read the video's details (%s); sending it without them", e)
        return item
    if not info.vcodec:
        return item
    w, h = info.width, info.height
    if w and h and info.rotation in (90, 270):   # a phone video filmed upright
        w, h = h, w
    thumb = await _thumb(ctx, item, info.duration)
    return dataclasses.replace(item, duration=round(info.duration) if info.duration else None,
                               width=w, height=h, thumb=thumb)


async def _thumb(ctx: JobContext, item: MediaItem, duration: float | None):
    out = item.path.with_name(item.path.stem + ".thumb.jpg")
    at = min(1.0, (duration or 0) / 2)
    for quality in (4, 10, 20):   # smaller each try until it fits in 200 KB
        res = await ctx.runner.run(
            ["ffmpeg", "-y", "-v", "error", "-ss", f"{at:.2f}", "-i", str(item.path), "-frames:v", "1",
             "-vf", f"scale={THUMB_SIDE}:{THUMB_SIDE}:force_original_aspect_ratio=decrease",
             "-q:v", str(quality), str(out)], timeout=ctx.settings.timeout_probe_s, stage="thumb")
        if res.returncode != 0 or not out.exists():
            return None
        if out.stat().st_size <= THUMB_MAX_BYTES:
            return out
    out.unlink(missing_ok=True)
    return None
