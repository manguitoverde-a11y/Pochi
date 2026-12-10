"""/audio: turn a video's sound into an MP3 that fits under Telegram's limit."""
from __future__ import annotations

from ..core.errors import InvalidInput
from ..core.models import JobContext, MediaItem
from ..text import messages as M
from .probe import probe

BITRATES = (192, 160, 128, 112, 96, 80, 64, 56, 48, 40, 32)   # kbps, best first


def audio_bitrate(duration: float | None, limit_bytes: int) -> int | None:
    """192 kbps when it fits, otherwise the best standard MP3 rate that fits; None if nothing does."""
    if not duration:
        return BITRATES[0]
    fits = limit_bytes * 0.95 * 8 / duration / 1000
    return next((b for b in BITRATES if b <= fits), None)


async def extract_audio(ctx: JobContext, item: MediaItem) -> MediaItem:
    info = await probe(ctx.runner, item.path, timeout=ctx.settings.timeout_probe_s)
    if not info.acodec:
        raise InvalidInput(M.NO_AUDIO)
    kbps = audio_bitrate(info.duration, ctx.settings.max_upload_bytes)
    if kbps is None:
        raise InvalidInput(M.AUDIO_TOO_LONG)
    out = item.path.with_name(item.path.stem + ".audio.mp3")
    await ctx.runner.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", str(item.path), "-map", "0:a:0", "-vn",
                          "-c:a", "libmp3lame", "-b:a", f"{kbps}k", str(out)],
                         timeout=ctx.settings.timeout_remux_s + (info.duration or 0), stage="processing")
    return MediaItem(out, "audio")
