"""Make videos play in Telegram and WhatsApp: MP4 + faststart, H.264 8-bit, AAC stereo ≤128 kbps."""
from __future__ import annotations

import dataclasses

from pathlib import Path
import logging
from typing import Literal

from ..core.errors import ToolFailed, TooLarge
from ..core.models import JobContext, MediaItem
from ..core.progress import parse_ffmpeg_progress
from ..text import messages as M
from .audio import plan_audio
from .probe import ProbeInfo, probe

log = logging.getLogger(__name__)

X264 = ["-c:v", "libx264", "-preset", "veryfast", "-crf", "23", "-pix_fmt", "yuv420p",
        "-vf", "scale=trunc(iw/2)*2:trunc(ih/2)*2"]
AAC = ["-c:a", "aac", "-b:a", "128k", "-ac", "2"]
PLAYABLE_PIX_FMTS = (None, "yuv420p", "yuvj420p")


KEEP_CODECS = ("h264", "hevc")   # 🏴‍☠️ torrents: only repackaged (seconds), never rebuilt frame by frame


def video_plan(info: ProbeInfo, keep: bool = False) -> Literal["copy", "reencode"]:
    """H.264 in 8-bit 4:2:0 plays everywhere (Telegram, WhatsApp); everything else is re-encoded.
    keep (torrents): H.264 and HEVC in any bit depth are kept as they are; only old codecs get re-made."""
    if keep and info.vcodec in KEEP_CODECS:
        return "copy"
    return "copy" if info.vcodec == "h264" and info.pix_fmt in PLAYABLE_PIX_FMTS else "reencode"


def reencode_timeout(ctx: JobContext, duration: float | None) -> float:
    return max(ctx.settings.timeout_reencode_min_s, 3 * (duration or 0))


async def run_ffmpeg(ctx: JobContext, args: list[str], out: Path, timeout: float, stage: str,
                     duration: float | None = None) -> Path:
    progress = getattr(ctx, "progress", None)
    nice = ["nice", "-n", "15"] if getattr(ctx, "low_priority", False) else []   # the slow line yields the CPU
    if progress is not None and duration:
        async def on_line(line: str) -> None:
            pct = parse_ffmpeg_progress(line, duration)
            if pct is not None:
                await progress(pct)
        res = await ctx.runner.run([*nice, "ffmpeg", "-hide_banner", "-v", "error", "-y", *args, "-progress", "pipe:1",
                                    "-nostats", str(out)], timeout=timeout, stage=stage, on_output=on_line)
    else:
        res = await ctx.runner.run([*nice, "ffmpeg", "-hide_banner", "-v", "error", "-y", *args, str(out)],
                                   timeout=timeout, stage=stage)
    if res.returncode != 0 or not out.exists():
        raise ToolFailed("ffmpeg", res.tail())
    return out


async def remux_for_telegram(ctx: JobContext, src: Path, out: Path, info: ProbeInfo) -> Path:
    """The v1 'ultimate remux': MP4 + faststart, H.264 video, AAC stereo ≤128 kbps audio."""
    vp = video_plan(info, keep=getattr(ctx, "keep_codecs", False))
    ap = await plan_audio(ctx, src, info)
    vdesc = f"video {info.vcodec} {info.pix_fmt or ''}".rstrip() + (" -> copy" if vp == "copy" else " -> H.264")
    log.info("Remux check %s: %s, %s", src.name, vdesc, ap.describe(info))
    vargs = ["-c:v", "copy"] if vp == "copy" else X264
    if vp == "copy" and info.vcodec == "hevc":
        vargs = vargs + ["-tag:v", "hvc1"]   # how iPhones and Macs recognise HEVC in an MP4
    args = ["-i", str(src), "-map", "0:v:0", "-map", "0:a:0?", *vargs, *ap.args(), "-movflags", "+faststart"]
    timeout = ctx.settings.timeout_remux_s if vp == "copy" else reencode_timeout(ctx, info.duration)
    return await run_ffmpeg(ctx, args, out, timeout, "remux" if vp == "copy" else "reencode",
                            None if vp == "copy" else info.duration)


def size_plan(settings, size: int, duration: float | None) -> Literal["send", "squeeze", "too_big"]:
    """send it, squeeze it to ~40 MB first, or too big.
    Normal: everything over 50 MB is squeezed. Big files: only what's ≤150 MB and ≤5 min (it still looks
    good at 40 MB and plays inline in WhatsApp); anything else goes as it is, up to 1.8 GB."""
    if size <= min(settings.squeeze_to_bytes, settings.max_upload_bytes):
        return "send"
    if not settings.big_files:
        return "squeeze"
    if size <= settings.squeeze_under_bytes and (duration is None or duration <= settings.squeeze_max_s):
        return "squeeze"
    return "send" if size <= settings.max_upload_bytes else "too_big"


def check_size(ctx: JobContext, path: Path) -> None:
    size = path.stat().st_size
    if size > ctx.settings.max_upload_bytes:
        raise TooLarge(size)


async def fit(ctx: JobContext, path: Path, info: ProbeInfo) -> MediaItem:
    """A finished MP4 video: send it, or compress it first (see size_plan)."""
    size = path.stat().st_size
    plan = size_plan(ctx.settings, size, info.duration)
    if plan == "squeeze":
        from .compress import compress_to_fit
        try:
            return await compress_to_fit(ctx, path, info)
        except TooLarge:
            if not ctx.settings.big_files:
                raise
            log.info("Couldn't squeeze %s to 40 MB; big files: sending it as it is", path.name)
            if path.suffix != ".mp4" or not path.stem.endswith(".tg"):
                out = path.with_name(path.stem + ".tg.mp4")
                await remux_for_telegram(ctx, path, out, info)
                path.unlink(missing_ok=True)
                path = out
            return MediaItem(path, "video")
    if plan == "too_big" and getattr(ctx, "allow_parts", False):
        return MediaItem(path, "video")   # the caller cuts it into parts
    if plan == "too_big":
        raise TooLarge(size, limit_mb=ctx.settings.max_upload_bytes // 1_000_000, message=M.TOO_BIG_EVEN_BIG)
    return MediaItem(path, "video")


async def make_telegram_ready(ctx: JobContext, item: MediaItem, max_duration: float | None = None) -> MediaItem:
    """max_duration: the most it can last (a /live recording: what we asked for). Streams' clocks break
    with ads and hiccups, and a wrong length makes the squish aim wrong."""
    if item.kind == "photo":
        from .images import prepare_photo
        item = await prepare_photo(ctx, item)
    if item.kind != "video":
        check_size(ctx, item.path)
        return item
    info = await probe(ctx.runner, item.path, timeout=ctx.settings.timeout_probe_s)
    if max_duration and (not info.duration or info.duration > max_duration * 1.1):
        log.info("Using the recorded length (%.0f s) instead of the reported %s", max_duration, info.duration)
        info = dataclasses.replace(info, duration=float(max_duration))
    if not info.vcodec:
        check_size(ctx, item.path)
        return MediaItem(item.path, "audio" if info.acodec else item.kind)
    plan = size_plan(ctx.settings, item.path.stat().st_size, info.duration)
    if plan == "squeeze" or (plan == "too_big" and not getattr(ctx, "allow_parts", False)):
        return await fit(ctx, item.path, info)  # compressing also converts: skip the separate remux
    out = item.path.with_name(item.path.stem + ".tg.mp4")
    await remux_for_telegram(ctx, item.path, out, info)
    item.path.unlink(missing_ok=True)
    return await fit(ctx, out, info)
