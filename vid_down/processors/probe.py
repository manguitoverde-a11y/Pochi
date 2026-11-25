"""ffprobe wrapper."""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from ..core.errors import ToolFailed
from ..engines.runner import Runner


@dataclass
class ProbeInfo:
    vcodec: str | None
    acodec: str | None
    duration: float | None
    width: int | None
    height: int | None
    size: int
    format_name: str


async def probe(runner: Runner, path: Path, *, timeout: float) -> ProbeInfo:
    res = await runner.run(["ffprobe", "-v", "error", "-print_format", "json", "-show_format", "-show_streams",
                            str(path)], timeout=timeout, stage="probe")
    if res.returncode != 0:
        raise ToolFailed("ffprobe", res.tail())
    try:
        data = json.loads(res.stdout or "{}")
    except ValueError:
        raise ToolFailed("ffprobe", "bad json") from None
    streams = data.get("streams") or []
    fmt = data.get("format") or {}
    v = next((s for s in streams if s.get("codec_type") == "video"
              and not (s.get("disposition") or {}).get("attached_pic")), None)
    a = next((s for s in streams if s.get("codec_type") == "audio"), None)
    dur = fmt.get("duration") or (v or {}).get("duration")
    try:
        duration = float(dur) if dur is not None else None
    except ValueError:
        duration = None
    size = int(fmt.get("size") or (Path(path).stat().st_size if Path(path).exists() else 0))
    return ProbeInfo(vcodec=(v or {}).get("codec_name"), acodec=(a or {}).get("codec_name"), duration=duration,
                     width=(v or {}).get("width"), height=(v or {}).get("height"), size=size,
                     format_name=fmt.get("format_name", ""))
