"""/convert: any video → MP4 (H.264/AAC stereo), sent as a playable video."""
from __future__ import annotations

from pathlib import Path

from ..core.errors import InvalidInput
from ..core.models import JobContext, MediaItem
from ..text.messages import NOT_A_VIDEO
from .probe import probe
from .telegram_ready import fit, remux_for_telegram


async def convert(ctx: JobContext, src: Path) -> MediaItem:
    info = await probe(ctx.runner, src, timeout=ctx.settings.timeout_probe_s)
    if not info.vcodec:
        raise InvalidInput(NOT_A_VIDEO)
    out = src.with_name(src.stem + ".converted.mp4")
    await remux_for_telegram(ctx, src, out, info)
    return await fit(ctx, out, info)
