"""💬 Subtitles burned into the picture, so they show everywhere: Telegram's own player and WhatsApp ignore
subtitle tracks. The whole video is re-made (720p at most, to keep it quick on a Pi), at low priority so
other downloads keep moving."""
from __future__ import annotations

import logging
import time
import re
from pathlib import Path

from ..core.errors import UserFacingError
from ..core.models import JobContext, MediaItem
from .probe import probe

log = logging.getLogger(__name__)

EXTS = {".srt", ".vtt", ".ass", ".ssa"}
MAX_SHIFT_S = 600          # /subs +N: up to 10 minutes either way
HEIGHT = 720               # bigger videos come out at 720p (much faster to re-make, still sharp on phones)


def is_subtitle(path: Path) -> bool:
    return path.suffix.lower() in EXTS


_LANG_WORDS = {
    "en": {"en", "eng", "english", "ingles"},
    "es": {"es", "spa", "spanish", "espanol", "español", "esp", "lat", "latino", "latin", "castellano"},
    "pt": {"pt", "por", "portuguese", "portugues", "português", "ptbr", "brazilian", "brazil", "br"},
}


def language_of(path: Path) -> str | None:
    """'Show.S01E01.es.srt' -> 'es'; 'Portuguese (Brazil).srt' -> 'pt'; no clue -> None."""
    words = set(re.split(r"[^\w]+", path.stem.lower().replace("pt-br", "ptbr")))
    for lang, names in _LANG_WORDS.items():
        if words & names:
            return lang
    return None


def as_file(subs: Path, video_name: str, lang: str | None, offset: float = 0.0,
            outdir: Path | None = None) -> MediaItem:
    """📎 The subtitle as a file to go next to the video: named like it, UTF-8, moved if asked."""
    name = re.sub(r'[\\/:*?"<>|]', "_", video_name).strip()[:80] or "subtitles"
    out = (outdir or subs.parent) / f"{name}{'.' + lang if lang else ''}{subs.suffix.lower()}"
    out.write_text(shift(read_subs(subs), offset, subs.suffix), encoding="utf-8")
    return MediaItem(out, "document")


def parse_offset(text: str | None) -> float:
    """'+2.5' / '-1' / '3s' / '-0,5' -> seconds to move the subtitles (later is +)."""
    t = (text or "").strip().lower().replace(",", ".")
    if not t:
        return 0.0
    m = re.fullmatch(r"([+-]?)(\d+(?:\.\d+)?)s?", t)
    if not m or abs(float(m.group(2))) > MAX_SHIFT_S:
        raise ValueError("Use seconds, like /subs +2.5 (later) or /subs -1 (earlier).")
    return float(m.group(1) + m.group(2))


def read_subs(path: Path) -> str:
    raw = path.read_bytes()
    for enc in ("utf-8-sig", "cp1252"):
        try:
            return raw.decode(enc).replace("\r\n", "\n")
        except UnicodeDecodeError:
            continue
    return raw.decode("latin-1").replace("\r\n", "\n")


def _ms(h, m, s, frac: str) -> int:
    return ((int(h or 0) * 60 + int(m)) * 60 + int(s)) * 1000 + int((frac + "000")[:3])


def _hms(ms: int) -> tuple[int, int, int, int]:
    ms = max(0, ms)
    return ms // 3_600_000, ms // 60_000 % 60, ms // 1000 % 60, ms % 1000


def shift(text: str, seconds: float, ext: str) -> str:
    if not seconds:
        return text
    delta = round(seconds * 1000)
    ext = ext.lower()
    if ext in (".ass", ".ssa"):
        def ass(m):
            h, mi, s, cs = _hms(_ms(m.group(1), m.group(2), m.group(3), m.group(4)) + delta)
            return f"{h}:{mi:02d}:{s:02d}.{cs // 10:02d}"
        return re.sub(r"^(Dialogue:[^,]*,)(.*)$",
                      lambda line: line.group(1) + re.sub(r"\b(\d+):(\d{2}):(\d{2})\.(\d{2})\b", ass,
                                                          line.group(2), count=2),
                      text, flags=re.M)
    sep = "," if ext == ".srt" else "."

    def stamp(m):
        h, mi, s, ms = _hms(_ms(m.group(1), m.group(2), m.group(3), m.group(4)) + delta)
        return f"{h:02d}:{mi:02d}:{s:02d}{sep}{ms:03d}"
    return re.sub(r"(?:(\d{1,2}):)?(\d{2}):(\d{2})[,.](\d{3})(?=\s*-->|\s*$|\s+(?!-->))", stamp, text, flags=re.M)


def match(videos: list[Path], subs: list[Path]) -> dict[Path, Path]:
    """Which subtitle goes with which video: one video takes the first one; episodes go by name."""
    if not videos or not subs:
        return {}
    if len(videos) == 1:
        return {videos[0]: subs[0]}
    key = lambda p: re.sub(r"[^a-z0-9]", "", p.stem.lower())   # noqa: E731
    out = {}
    for v in videos:
        for s in subs:
            if key(s).startswith(key(v)) or key(v).startswith(key(s)):
                out[v] = s
                break
    return out


def fonts_missing() -> bool:
    """libass needs at least one font, or the words come out invisible."""
    import subprocess
    try:
        out = subprocess.run(["fc-list"], capture_output=True, text=True, timeout=10).stdout
    except (OSError, subprocess.SubprocessError):
        return False   # can't tell: try anyway
    return not out.strip()


def burn_line(pct: float, elapsed_s: float) -> str:
    """One pochi-logs line while burning: a bar, the percent, and roughly how long is left (plain ASCII)."""
    filled = min(10, int(pct / 10 + 0.5))
    line = f"Subtitles: burning in [{'#' * filled}{'-' * (10 - filled)}] {int(pct)}%"
    if pct >= 2 and elapsed_s > 0:
        left = elapsed_s / pct * (100 - pct)
        line += f", about {max(1, round(left / 60))} min left"
    return line


AUDIO_KBPS = 160


def _limit(settings) -> int:
    """What the burned video must fit in: her upload limit with big files on, else the ~40 MB squeeze."""
    return settings.max_upload_bytes if settings.big_files else settings.squeeze_to_bytes
NO_CAP_KBPS = 8000   # 720p at CRF 23 never needs more than this: a cap above it changes nothing


def size_cap(duration: float | None, limit_bytes: int) -> list[str]:
    """📏 Burning re-makes the whole video anyway, so it aims under the size limit in the same go (no second,
    hours-long re-make to shrink it afterwards): the most picture per second that still fits, with room to spare."""
    if not duration:
        return []
    kbps = int(limit_bytes * 0.95 * 8 / duration / 1000) - AUDIO_KBPS
    if kbps >= NO_CAP_KBPS:
        return []
    kbps = max(kbps, 150)
    return ["-maxrate", f"{kbps}k", "-bufsize", f"{2 * kbps}k"]


async def burn(ctx: JobContext, video: Path, subs: Path, offset: float = 0.0) -> MediaItem:
    work = video.parent
    if fonts_missing():
        log.warning("Subtitles: no fonts on this Pi, run: sudo apt install fonts-dejavu-core")
        raise UserFacingError("💬 I can't draw subtitles yet: the boss needs to install a font on the Pi "
                              "(sudo apt install fonts-dejavu-core).", log_detail="no fonts")
    clean = work / ("subs_burn" + subs.suffix.lower())   # a plain name: ffmpeg's filter hates quotes/brackets
    clean.write_text(shift(read_subs(subs), offset, subs.suffix), encoding="utf-8")
    info = await probe(ctx.runner, video, timeout=ctx.settings.timeout_probe_s)
    duration = info.duration or 0
    if ctx.more_time is not None:   # a movie on a Pi takes a while (and if its length is unknown: 3 hours)
        ctx.more_time(max(1800, 900 + duration * 5) if duration else 3 * 3600)
    out = work / f"{video.stem}.burned.mp4"   # one per video: a season burns several in one folder
    log.info("Subtitles: burning them in (%d min of video, this takes a while)", round(duration / 60))
    state = {"step": 0, "t0": time.monotonic()}

    async def on_line(line: str) -> None:
        if line.startswith("out_time_us=") and duration:
            try:
                pct = min(99.0, int(line.split("=", 1)[1]) / 1e6 * 100 / duration)
            except ValueError:
                return
            if int(pct) // 5 * 5 > state["step"]:   # a line every 5%
                state["step"] = int(pct) // 5 * 5
                log.info("%s", burn_line(pct, time.monotonic() - state["t0"]))
            if ctx.progress is not None:
                await ctx.progress(pct)
    vf = (f"scale=-2:'min({HEIGHT},ih)',"
          f"subtitles=filename={clean.name}:charenc=UTF-8:force_style='Fontsize=22,Outline=2'")
    cmd = ["nice", "-n", "15", "ffmpeg", "-y", "-v", "error", "-nostats", "-progress", "pipe:1",
           "-i", str(video), "-map", "0:v:0", "-map", "0:a:0?", "-vf", vf,
           "-c:v", "libx264", "-preset", "veryfast", "-crf", "23", *size_cap(duration, _limit(ctx.settings)),
           "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", f"{AUDIO_KBPS}k", "-ac", "2", "-movflags", "+faststart", str(out)]
    res = await ctx.runner.run(cmd, timeout=max(1800, 900 + duration * 5) if duration else 3 * 3600,
                               stage="subtitles", cwd=work, on_output=on_line)
    if res.returncode != 0 or not out.exists():
        log.warning("Subtitles: ffmpeg failed: %s", (res.stderr or "")[-300:])
        raise UserFacingError("💬 I couldn't put those subtitles on the video. Is the subtitle file okay?",
                              log_detail="burn failed")
    log.info("Subtitles: done")
    return MediaItem(out, "video")
