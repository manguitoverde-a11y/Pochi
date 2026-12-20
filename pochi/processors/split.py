"""✂️ A video too big for Telegram (a 45-min live past 1.8 GB) goes out in parts.

The parts are copied, never re-made (seconds, same quality), cut at keyframes so each one plays on its own,
each aimed at 90% of the limit so a keyframe falling late still leaves room."""
from __future__ import annotations

import logging
import math

from ..core.models import JobContext, MediaItem
from .probe import probe

log = logging.getLogger(__name__)
AIM = 0.9


async def split_parts(ctx: JobContext, item: MediaItem, cap: int) -> list[MediaItem]:
    """[item] if it fits under cap, else its parts in order (part01.mp4, part02.mp4…)."""
    size = item.path.stat().st_size
    if size <= cap:
        return [item]
    info = await probe(ctx.runner, item.path, timeout=ctx.settings.timeout_probe_s)
    if not info.duration:
        return [item]   # no length to cut by: the size check later says it's too big
    count = math.ceil(size / (cap * AIM))
    seg = info.duration / count
    pattern = item.path.with_name(f"{item.path.stem}.part%02d.mp4")
    res = await ctx.runner.run(["ffmpeg", "-y", "-v", "error", "-i", str(item.path), "-map", "0", "-c", "copy",
                                "-f", "segment", "-segment_time", f"{seg:.2f}", "-reset_timestamps", "1",
                                "-segment_format_options", "movflags=+faststart", str(pattern)],
                               timeout=max(600, info.duration / 4), stage="processing")
    parts = sorted(item.path.parent.glob(f"{item.path.stem}.part*.mp4"))
    if res.returncode != 0 or not parts:
        log.warning("Couldn't cut the video into parts")
        return [item]
    item.path.unlink(missing_ok=True)
    log.info("Too big for one message: sending it in %d parts", len(parts))
    return [MediaItem(p, "video") for p in parts]
