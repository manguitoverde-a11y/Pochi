"""Make videos play inline in Telegram: MP4 + faststart; re-encode only when codecs need it."""
from __future__ import annotations

from pathlib import Path
from typing import Literal

from ..core.errors import ToolFailed, TooLarge
from ..core.models import JobContext, MediaItem
from .probe import ProbeInfo, probe

Plan = Literal["as_is", "faststart", "audio_only_reencode", "reencode"]

X264 = ["-c:v", "libx264", "-preset", "veryfast", "-crf", "23", "-pix_fmt", "yuv420p",
        "-vf", "scale=trunc(iw/2)*2:trunc(ih/2)*2"]
AAC = ["-c:a", "aac", "-b:a", "160k"]


def plan_ready(info: ProbeInfo, path: Path) -> Plan:
    if not info.vcodec:
        return "as_is"
    if info.vcodec == "h264":
        return "faststart" if info.acodec in (None, "aac") else "audio_only_reencode"
    return "reencode"


def codec_args(plan: Plan) -> list[str]:
    if plan == "faststart":
        return ["-c", "copy"]
    if plan == "audio_only_reencode":
        return ["-c:v", "copy", *AAC]
    return [*X264, *AAC]


def reencode_timeout(ctx: JobContext, duration: float | None) -> float:
    return max(ctx.settings.timeout_reencode_min_s, 3 * (duration or 0))


async def run_ffmpeg(ctx: JobContext, args: list[str], out: Path, timeout: float, stage: str) -> Path:
    res = await ctx.runner.run(["ffmpeg", "-hide_banner", "-v", "error", "-y", *args, str(out)],
                               timeout=timeout, stage=stage)
    if res.returncode != 0 or not out.exists():
        raise ToolFailed("ffmpeg", res.tail())
    return out


async def transcode(ctx: JobContext, src: Path, out: Path, plan: Plan, duration: float | None) -> Path:
    timeout = ctx.settings.timeout_remux_s if plan == "faststart" else reencode_timeout(ctx, duration)
    args = ["-i", str(src), "-map", "0:v:0", "-map", "0:a:0?", *codec_args(plan), "-movflags", "+faststart"]
    return await run_ffmpeg(ctx, args, out, timeout, "remux" if plan == "faststart" else "reencode")


def check_size(ctx: JobContext, path: Path) -> None:
    size = path.stat().st_size
    if size > ctx.settings.max_upload_bytes:
        raise TooLarge(size)


async def fit(ctx: JobContext, path: Path, info: ProbeInfo) -> MediaItem:
    """A finished MP4 video: send it, or compress it first if it's over Telegram's limit."""
    if path.stat().st_size > ctx.settings.max_upload_bytes:
        from .compress import compress_to_fit
        return await compress_to_fit(ctx, path, info)
    return MediaItem(path, "video")


async def make_telegram_ready(ctx: JobContext, item: MediaItem) -> MediaItem:
    if item.kind != "video":
        check_size(ctx, item.path)
        return item
    info = await probe(ctx.runner, item.path, timeout=ctx.settings.timeout_probe_s)
    plan = plan_ready(info, item.path)
    if plan == "as_is":
        check_size(ctx, item.path)
        return MediaItem(item.path, "audio" if info.acodec else item.kind)
    if item.path.stat().st_size > ctx.settings.max_upload_bytes:
        return await fit(ctx, item.path, info)  # compressing also converts: skip the separate remux
    out = item.path.with_name(item.path.stem + ".tg.mp4")
    await transcode(ctx, item.path, out, plan, info.duration)
    item.path.unlink(missing_ok=True)
    return await fit(ctx, out, info)
