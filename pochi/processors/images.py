"""Check what an image file really is (from its first bytes, not its name) and make it something
Telegram can show: a web page is an error, AVIF/HEIC/unknown images become JPEG, wrong names are fixed."""
from __future__ import annotations

import logging
from pathlib import Path

from ..core.errors import ToolFailed
from ..core.models import JobContext, MediaItem

log = logging.getLogger(__name__)

EXT = {"jpeg": ".jpg", "png": ".png", "webp": ".webp", "gif": ".gif"}
SENDABLE = set(EXT)          # Telegram shows these directly


def sniff(path: Path) -> str | None:
    head = Path(path).read_bytes()[:64]
    if head.startswith(b"\xff\xd8\xff"):
        return "jpeg"
    if head.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png"
    if head.startswith((b"GIF87a", b"GIF89a")):
        return "gif"
    if head[:4] == b"RIFF" and head[8:12] == b"WEBP":
        return "webp"
    if head[4:8] == b"ftyp":
        brand = head[8:12]
        if brand in (b"avif", b"avis"):
            return "avif"
        if brand in (b"heic", b"heix", b"mif1", b"msf1", b"heim", b"heis"):
            return "heic"
    text = head.lstrip().lower()
    if text.startswith((b"<!doctype html", b"<html", b"<?xml", b"<head", b"<body")):
        return "html"
    return None


async def prepare_photo(ctx: JobContext, item: MediaItem) -> MediaItem:
    kind = sniff(item.path)
    if kind == "html":
        raise ToolFailed("image", f"the site sent a web page instead of the image ({item.path.name})")
    if kind in SENDABLE:
        path = item.path
        if path.suffix.lower() not in (EXT[kind], ".jpeg" if kind == "jpeg" else EXT[kind]):
            path = path.with_suffix(EXT[kind])
            item.path.rename(path)
            log.info("Image %s is really %s; renamed to %s", item.path.name, kind.upper(), path.name)
        return MediaItem(path, "animation" if kind == "gif" else "photo")
    # AVIF, HEIC or something unknown: let ffmpeg turn it into a JPEG Telegram can show.
    from .telegram_ready import run_ffmpeg
    out = item.path.with_name(item.path.stem + ".conv.jpg")
    log.info("Image %s is %s; converting to JPEG", item.path.name, (kind or "an unknown format").upper())
    await run_ffmpeg(ctx, ["-i", str(item.path), "-frames:v", "1", "-q:v", "2"], out,
                     ctx.settings.timeout_remux_s, "image")
    item.path.unlink(missing_ok=True)
    return MediaItem(out, "photo")
