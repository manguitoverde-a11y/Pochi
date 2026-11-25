"""/convert: any video → MP4 (H.264/AAC), sent as a playable video."""
from __future__ import annotations

from pathlib import Path

from ..core.errors import InvalidInput
from ..core.models import JobContext, MediaItem
from .probe import probe
from .telegram_ready import check_size, plan_ready, transcode


async def convert(ctx: JobContext, src: Path) -> MediaItem:
    info = await probe(ctx.runner, src, timeout=ctx.settings.timeout_probe_s)
    if not info.vcodec:
        raise InvalidInput("That file has no video I can convert.")
    plan = plan_ready(info, src)
    out = src.with_name(src.stem + ".converted.mp4")
    await transcode(ctx, src, out, plan, info.duration)
    check_size(ctx, out)
    return MediaItem(out, "video")
