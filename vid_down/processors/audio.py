"""Audio rules from v1's remux, so files play right in Telegram *and* WhatsApp:
AAC, 2 channels, at most 128 kbps. Mono is copied to both sides; stereo whose sound is only on one
side gets that side copied to both. Real stereo (both sides have sound) is left alone."""
from __future__ import annotations

import logging
import re
from dataclasses import dataclass
from pathlib import Path

from ..core.models import JobContext
from .probe import ProbeInfo

log = logging.getLogger(__name__)

MAX_KBPS = 128
SILENT_DB = -60.0          # a channel quieter than this has no real sound
ONE_SIDED_GAP_DB = 30.0    # ...while the other side is at least this much louder
CHECK_SECONDS = 300        # measure the first 5 minutes; enough to tell, and fast
DUP_LEFT = "pan=stereo|c0=c0|c1=c0"
DUP_RIGHT = "pan=stereo|c0=c1|c1=c1"
REENCODE = ["-c:a", "aac", "-b:a", f"{MAX_KBPS}k", "-ac", "2"]
_RMS = re.compile(r"RMS level dB:\s*(-?inf|-?\d+(?:\.\d+)?)")


@dataclass
class AudioPlan:
    copy: bool
    filter: str | None
    reason: str

    def args(self) -> list[str]:
        if self.copy:
            return ["-c:a", "copy"]
        return [*REENCODE, *(["-af", self.filter] if self.filter else [])]

    def describe(self, info: ProbeInfo) -> str:
        if not info.acodec:
            return "no audio"
        src = f"{info.acodec} {info.channels or '?'}ch {(info.abitrate or 0) // 1000 or '?'} kbps"
        if self.copy:
            return f"audio {src} -> copy"
        side = {DUP_LEFT: ", left copied to both sides", DUP_RIGHT: ", right copied to both sides"}.get(
            self.filter or "", "")
        return f"audio {src} -> AAC {MAX_KBPS}k stereo{side} ({self.reason})"


def parse_astats(text: str) -> list[float]:
    return [float(m.group(1)) for m in _RMS.finditer(text)]


def channel_filter(channels: int | None, rms: list[float]) -> str | None:
    if channels == 1:
        return DUP_LEFT
    if channels == 2 and len(rms) >= 2:
        left, right = rms[0], rms[1]
        if left > SILENT_DB and right <= SILENT_DB and left - right >= ONE_SIDED_GAP_DB:
            return DUP_LEFT
        if right > SILENT_DB and left <= SILENT_DB and right - left >= ONE_SIDED_GAP_DB:
            return DUP_RIGHT
    return None


def decide_audio(info: ProbeInfo, filt: str | None) -> AudioPlan:
    if not info.acodec:
        return AudioPlan(True, None, "no audio")
    reasons = []
    if info.acodec != "aac":
        reasons.append(info.acodec)
    if info.channels == 1:
        reasons.append("mono")
    elif info.channels not in (None, 2):
        reasons.append(f"{info.channels} channels")
    if info.abitrate is None:
        reasons.append("unknown bitrate")       # v1 re-encoded these too
    elif info.abitrate // 1000 > MAX_KBPS:
        reasons.append(f"over {MAX_KBPS} kbps")
    if filt and info.channels == 2:
        reasons.append("sound on one side only")
    if reasons:
        return AudioPlan(False, filt, ", ".join(reasons))
    return AudioPlan(True, None, "already AAC stereo ≤128 kbps")


async def check_balance(ctx: JobContext, path: Path, info: ProbeInfo) -> str | None:
    """Mono -> filter; stereo -> measure each side's loudness; anything else -> None."""
    if info.channels == 1:
        return DUP_LEFT
    if info.channels != 2:
        return None
    res = await ctx.runner.run(
        ["ffmpeg", "-hide_banner", "-v", "info", "-t", str(CHECK_SECONDS), "-i", str(path), "-map", "0:a:0",
         "-af", "astats=measure_overall=none:measure_perchannel=RMS_level", "-f", "null", "-"],
        timeout=max(60.0, ctx.settings.timeout_probe_s * 4), stage="audio-check")
    if res.returncode != 0:
        log.warning("Audio balance check failed; leaving channels as they are")
        return None
    return channel_filter(2, parse_astats(res.stderr))


async def plan_audio(ctx: JobContext, path: Path, info: ProbeInfo) -> AudioPlan:
    return decide_audio(info, await check_balance(ctx, path, info))
