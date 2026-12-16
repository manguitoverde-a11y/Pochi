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
    channels: int | None = None      # audio channels
    abitrate: int | None = None      # audio bits per second, when the container reports it
    pix_fmt: str | None = None       # e.g. yuv420p; WhatsApp only plays 8-bit 4:2:0
    rotation: int = 0                # 90/270: a phone video filmed upright (shown turned)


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
                     format_name=fmt.get("format_name", ""), channels=(a or {}).get("channels"),
                     abitrate=_int((a or {}).get("bit_rate")), pix_fmt=(v or {}).get("pix_fmt"),
                     rotation=_rotation(v or {}))


def _rotation(stream: dict) -> int:
    """How far the player turns the picture: the display matrix (new) or the old 'rotate' tag."""
    turn = None
    for side in stream.get("side_data_list") or []:
        if "rotation" in side:
            turn = side["rotation"]
    if turn is None:
        turn = (stream.get("tags") or {}).get("rotate")
    try:
        return int(round(float(turn))) % 360 if turn is not None else 0
    except (TypeError, ValueError):
        return 0


def _int(value) -> int | None:
    try:
        return int(value) if value is not None else None
    except ValueError:
        return None
