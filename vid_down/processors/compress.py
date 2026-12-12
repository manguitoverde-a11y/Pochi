"""Re-encode a video down to Telegram's size limit when no smaller download was available."""
from __future__ import annotations

import logging
from dataclasses import dataclass
from pathlib import Path

from ..core.errors import TooLarge, human_size
from ..text import messages as M
from ..core.models import JobContext, MediaItem
from .probe import ProbeInfo

log = logging.getLogger(__name__)
MB = 1024 * 1024
TARGET = 0.8             # aim for 40 of Telegram's 50 MB, like v1: room for overshoot, and a faster upload
LONG_TARGET = 0.92       # very long videos may use the full room rather than be refused
MAX_VIDEO_KBPS = 3000    # v1's cap for 1080p; more only makes a bigger, slower upload
MAX_FPS = 30             # 60 fps spends half the bits on extra frames


@dataclass
class CompressPlan:
    video_kbps: int
    audio_kbps: int
    height: int


def plan_compress(duration: float | None, limit_bytes: int, min_video_kbps: int = 150) -> CompressPlan:
    limit_mb = human_size(limit_bytes)
    if not duration or duration <= 0:
        raise TooLarge(0, message=M.UNKNOWN_LENGTH.format(limit=limit_mb))
    for target in (TARGET, LONG_TARGET):
        total = limit_bytes * 8 / 1000 / duration * target
        audio = 128 if total >= 1500 else 96 if total >= 600 else 64
        video = min(int(total - audio), MAX_VIDEO_KBPS)
        if video >= min_video_kbps:
            break
    else:
        raise TooLarge(0, message=M.TOO_LONG_EVEN_COMPRESSED)
    height = 1080 if video >= 2500 else 720 if video >= 1200 else 480 if video >= 600 else 360
    return CompressPlan(video, audio, height)


def compress_args(src: Path, plan: CompressPlan, audio_filter: str | None = None) -> list[str]:
    v = plan.video_kbps
    return ["-i", str(src), "-map", "0:v:0", "-map", "0:a:0?",
            "-c:v", "libx264", "-preset", "veryfast", "-b:v", f"{v}k", "-maxrate", f"{int(v * 1.5)}k",
            "-bufsize", f"{v * 2}k", "-pix_fmt", "yuv420p", "-fpsmax", str(MAX_FPS),
            "-vf", f"scale=-2:'trunc(min(ih,{plan.height})/2)*2'",
            "-c:a", "aac", "-b:a", f"{plan.audio_kbps}k", "-ac", "2",
            *(["-af", audio_filter] if audio_filter else []), "-movflags", "+faststart"]


async def compress_to_fit(ctx: JobContext, src: Path, info: ProbeInfo) -> MediaItem:
    from .telegram_ready import reencode_timeout, run_ffmpeg  # avoid an import cycle

    limit = ctx.settings.max_upload_bytes
    plan = plan_compress(info.duration, limit, ctx.settings.compress_min_video_kbps)
    from .audio import check_balance
    audio_filter = await check_balance(ctx, src, info) if info.acodec else None
    await ctx.report("compressing")
    out = src.with_name(src.stem + ".small.mp4")
    for attempt in (1, 2):
        log.info("Compressing %s (%.0f s) to %d kbps video / %dp, attempt %d",
                 src.name, info.duration or 0, plan.video_kbps, plan.height, attempt)
        await run_ffmpeg(ctx, compress_args(src, plan, audio_filter), out, reencode_timeout(ctx, info.duration),
                         "compress", info.duration)
        size = out.stat().st_size
        if size <= limit:
            log.info("Compressed %s -> %.1f MB", src.name, size / 1e6)
            src.unlink(missing_ok=True)
            return MediaItem(out, "video")
        plan = CompressPlan(int(plan.video_kbps * limit / size * 0.85), plan.audio_kbps, plan.height)
        if plan.video_kbps < ctx.settings.compress_min_video_kbps:
            break
    out.unlink(missing_ok=True)
    raise TooLarge(size, message=M.TOO_LONG_EVEN_COMPRESSED)
