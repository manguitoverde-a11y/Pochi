"""🖼️ /pfp: turn a video or photo into Pochi's profile picture.

A video becomes a seamless boomerang: the first 5 seconds, cropped to a centered square, played forward and
then backward (10 s, so the last frame meets the first and the loop never jumps). No sound: Telegram's
animated profile pictures are silent. A photo becomes a centered square picture."""
from __future__ import annotations

from pathlib import Path

from ..core.errors import ToolFailed

CLIP_S = 5.0            # forward part; the loop is twice this
SIZE = 800              # Telegram's size for profile pictures
MAX_BYTES = 2_000_000   # keep animated pictures small, so they load fast everywhere
CRFS = (26, 31, 36)     # quality steps if the first try comes out too big

_SQUARE = f"crop='min(iw,ih)':'min(iw,ih)',scale={SIZE}:{SIZE}:flags=lanczos"


def boomerang_args(src: Path, out: Path, crf: int) -> list[str]:
    graph = (f"[0:v]trim=0:{CLIP_S},setpts=PTS-STARTPTS,{_SQUARE},fps=30,format=yuv420p,split[f][b];"
             "[b]reverse[r];[f][r]concat=n=2:v=1:a=0[v]")
    return ["ffmpeg", "-v", "error", "-y", "-i", str(src), "-filter_complex", graph, "-map", "[v]", "-an",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", str(crf), "-movflags", "+faststart", str(out)]


def still_args(src: Path, out: Path) -> list[str]:
    return ["ffmpeg", "-v", "error", "-y", "-i", str(src), "-vf", _SQUARE, "-frames:v", "1", "-q:v", "2", str(out)]


async def make_avatar(runner, src: Path, workdir: Path, animated: bool) -> Path:
    """The finished file: a looping MP4 (animated) or a JPG."""
    if not animated:
        out = Path(workdir) / "pfp.jpg"
        res = await runner.run(still_args(src, out), timeout=60, stage="pfp")
        if res.returncode != 0 or not out.exists():
            raise ToolFailed("pfp", res.tail())
        return out
    out = Path(workdir) / "pfp.mp4"
    for crf in CRFS:
        res = await runner.run(boomerang_args(src, out, crf), timeout=180, stage="pfp")
        if res.returncode != 0 or not out.exists():
            raise ToolFailed("pfp", res.tail())
        if out.stat().st_size <= MAX_BYTES:
            return out
    raise ToolFailed("pfp", "the loop stays too big even at low quality")
