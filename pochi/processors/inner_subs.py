"""📜 Subtitles inside the video: an MKV can carry dozens of subtitle tracks. Pochi picks the one in the
person's language (Spanish: Latin America first; Portuguese: Brazil first) and pulls it out as a .srt, so
it's handled like a separate subtitle file: burned in or sent next to the video.

Only text tracks work. Blu-ray picture subtitles (PGS) can't become a .srt, and "forced" tracks only cover
the foreign bits, so both are skipped."""
from __future__ import annotations

import json
import logging
from pathlib import Path

log = logging.getLogger(__name__)

TEXT_CODECS = {"subrip", "srt", "ass", "ssa", "mov_text", "webvtt", "text"}
CODES = {"es": {"spa", "es", "esp", "es-419", "es-es", "es-mx"},
         "en": {"eng", "en", "en-us", "en-gb"},
         "pt": {"por", "pt", "pob", "pt-br", "pt-pt"}}
WORDS = {"es": ("spanish", "español", "espanol", "castellano"),
         "en": ("english",),
         "pt": ("portuguese", "português", "portugues")}
FAVORITE = {"es": ("latin", "419", "latam", "mexic"), "pt": ("brazil", "brasil", "pt-br", "pob")}


def _lang_of(stream: dict, lang: str) -> bool:
    tags = stream.get("tags") or {}
    code = (tags.get("language") or "").lower()
    title = (tags.get("title") or "").lower()
    return code in CODES.get(lang, set()) or any(w in title for w in WORDS.get(lang, ()))


def _forced(stream: dict) -> bool:
    title = ((stream.get("tags") or {}).get("title") or "").lower()
    return bool((stream.get("disposition") or {}).get("forced")) or "forced" in title


def pick_track(streams: list[dict], lang: str) -> dict | None:
    """The best text subtitle track in `lang`, or None."""
    ok = [s for s in streams if s.get("codec_type") == "subtitle" and s.get("codec_name") in TEXT_CODECS
          and _lang_of(s, lang) and not _forced(s)]
    if not ok:
        return None

    def score(s: dict) -> tuple:
        tags = s.get("tags") or {}
        text = f"{tags.get('language', '')} {tags.get('title', '')}".lower()
        return (any(w in text for w in FAVORITE.get(lang, ())), bool((s.get("disposition") or {}).get("default")),
                "sdh" not in text)
    return max(ok, key=score)


async def extract(ctx, video: Path, lang: str, outdir: Path | None = None) -> Path | None:
    """Pull the `lang` subtitle track out of the video as a .srt. None if there isn't a usable one."""
    timeout = getattr(ctx.settings, "timeout_probe_s", 60)
    res = await ctx.runner.run(["ffprobe", "-v", "error", "-print_format", "json", "-show_streams",
                                "-select_streams", "s", str(video)], timeout=timeout, stage="probe")
    try:
        streams = json.loads(res.stdout or "{}").get("streams") or [] if res.returncode == 0 else []
    except ValueError:
        streams = []
    if not streams:
        return None
    best = pick_track(streams, lang)
    if best is None:
        pictures = any(s.get("codec_name") not in TEXT_CODECS for s in streams if _lang_of(s, lang))
        log.info("Subtitles: %d track(s) inside, none usable in %s%s", len(streams), lang,
                 " (picture subtitles, can't convert)" if pictures else "")
        return None
    out = (outdir or video.parent) / f"{video.stem}.inner.{lang}.srt"
    res = await ctx.runner.run(["ffmpeg", "-y", "-v", "error", "-i", str(video), "-map", f"0:{best['index']}",
                                "-c:s", "srt", str(out)], timeout=max(timeout, 300), stage="subtitles")
    if res.returncode != 0 or not out.exists() or out.stat().st_size == 0:
        log.warning("Subtitles: couldn't pull out the %s track", lang)
        return None
    title = ((best.get("tags") or {}).get("title") or "").encode("ascii", "ignore").decode()[:40]
    log.info("Subtitles: using the %s track inside the video%s", lang, f" ({title})" if title else "")
    return out
