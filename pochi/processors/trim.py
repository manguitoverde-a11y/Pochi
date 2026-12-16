"""/trim: fast keyframe cut by default, frame-accurate with `exact`."""
from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from ..core.errors import InvalidInput
from ..core.models import JobContext, MediaItem
from .audio import plan_audio
from .probe import ProbeInfo, probe
from .telegram_ready import X264, fit, reencode_timeout, run_ffmpeg, video_plan

from ..text import messages as M

_TIME = r"\d+(?::\d{1,2}){0,2}(?:\.\d+)?"
_RE = re.compile(rf"^\s*(exact\s+)?({_TIME})\s*-\s*({_TIME})\s*$", re.IGNORECASE)


@dataclass
class TrimSpec:
    start: float
    end: float
    exact: bool


def parse_time(text: str) -> float:
    parts = text.split(":")
    nums = [float(p) for p in parts]
    if any(n >= 60 for n in nums[1:]):
        raise ValueError(M.TRIM_USAGE)
    total = 0.0
    for n in nums:
        total = total * 60 + n
    return total


def parse_trim(args: str) -> TrimSpec:
    m = _RE.match(args or "")
    if not m:
        raise ValueError(M.TRIM_USAGE)
    start, end = parse_time(m.group(2)), parse_time(m.group(3))
    if end <= start:
        raise ValueError(M.TRIM_ORDER)
    return TrimSpec(start, end, bool(m.group(1)))


def fmt_time(seconds: float) -> str:
    s = int(seconds)
    h, rem = divmod(s, 3600)
    m, sec = divmod(rem, 60)
    return f"{h}:{m:02d}:{sec:02d}" if h else f"{m}:{sec:02d}"


KEYFRAME_SLACK_S = 0.5   # a fast (copy) cut may start this much early; more than that → cut precisely


async def keyframe_gap(ctx: JobContext, src: Path, start: float) -> float | None:
    """How far before `start` the nearest keyframe is (a copy cut has to begin there). None = unknown."""
    if start <= 0:
        return 0.0
    res = await ctx.runner.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-skip_frame", "nokey",
                                "-show_entries", "frame=pts_time,best_effort_timestamp_time", "-of", "csv=p=0",
                                "-read_intervals", f"{max(0.0, start - 60):.3f}%{start + 0.05:.3f}", str(src)],
                               timeout=ctx.settings.timeout_probe_s, stage="probe")
    if res.returncode != 0:
        return None
    times = []
    for line in res.stdout.splitlines():
        for part in line.split(","):
            try:
                times.append(float(part))
                break
            except ValueError:
                continue
    before = [t for t in times if t <= start + 0.01]
    return start - max(before) if before else None


async def trim(ctx: JobContext, src: Path, spec: TrimSpec, duration: float | None,
               info: ProbeInfo | None = None) -> MediaItem:
    if info is None:
        info = await probe(ctx.runner, src, timeout=ctx.settings.timeout_probe_s)
    end = spec.end
    if duration is not None:
        if spec.start >= duration:
            raise InvalidInput(M.trim_past_end(fmt_time(duration)))
        end = min(end, duration)
    length = end - spec.start
    out = src.with_name(f"{src.stem}.trim{'x' if spec.exact else ''}.mp4")
    audio = (await plan_audio(ctx, src, info)).args()
    precise = spec.exact or video_plan(info) == "reencode"
    if not precise:   # keyframes far before the start would make a copy cut seconds too long
        gap = await keyframe_gap(ctx, src, spec.start)
        precise = gap is None or gap > KEYFRAME_SLACK_S
    if precise:
        args = ["-i", str(src), "-ss", f"{spec.start:.3f}", "-t", f"{length:.3f}", "-map", "0:v:0", "-map",
                "0:a:0?", *X264, *audio, "-movflags", "+faststart"]
        await run_ffmpeg(ctx, args, out, reencode_timeout(ctx, length), "reencode")
    else:
        args = ["-ss", f"{spec.start:.3f}", "-i", str(src), "-t", f"{length:.3f}", "-map", "0:v:0", "-map",
                "0:a:0?", "-c:v", "copy", *audio, "-avoid_negative_ts", "make_zero", "-movflags", "+faststart"]
        await run_ffmpeg(ctx, args, out, ctx.settings.timeout_remux_s, "remux")
    return await fit(ctx, out, ProbeInfo("h264", "aac", length, None, None, out.stat().st_size, "mp4"))
