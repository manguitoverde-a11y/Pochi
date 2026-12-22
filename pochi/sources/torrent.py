"""🏴‍☠️ A torrent Seedr finished (see pochi/torrents.py): its files come to the Pi over HTTPS, then the folder
is deleted from Seedr (free accounts have 2 GB), whatever happens."""
from __future__ import annotations

import asyncio
import contextlib
import html
import logging
import re
from pathlib import Path

from ..core.errors import NotFound, TooLarge, human_size
from ..core.models import FetchResult, MediaItem, kind_for_path
from ..opensubs import movie_hash
from ..processors.archives import is_archive, unpack
from ..processors.inner_subs import extract
from ..processors.subtitles import as_file, burn, is_subtitle, language_of, match
from ..seedr import pick_files
from ..text.captions import line
from .base import host_in, path_parts

log = logging.getLogger(__name__)

SLOW_BYTES_PER_S = 2_000_000
MAX_UNPACKED = 10              # files sent from one archive at most   # extra job time for the transfer, assuming at least 2 MB/s


def folder_url(folder_id: int) -> str:
    return f"https://www.seedr.cc/folder/{int(folder_id)}"


def pretty(name: str) -> str:
    """'Big.Buck.Bunny.2008.1080p' -> 'Big Buck Bunny 2008 1080p'."""
    return re.sub(r"[._]+", " ", name or "").strip() or "torrent"


class Torrent:
    name = "torrent"

    async def _unpacked(self, got: list, ctx) -> list:
        """📦 Archives come out: the videos (or music, or photos) inside are sent instead of the archive."""
        out = []
        for path, name in got:
            if not is_archive(path):
                out.append((path, name))
                continue
            inside = await unpack(path, path.parent / (path.stem + "_unpacked"), ctx.settings.max_fetch_bytes * 2)
            keep = [(p, Path(name.stem) / n) for p, n in inside or []
                    if (kind_for_path(p) or is_subtitle(p)) and p.stat().st_size <= ctx.settings.max_fetch_bytes]
            if any(kind_for_path(p) for p, _ in keep):
                log.info("Torrent: unpacked %s, %d file(s) to send", path.suffix, len(keep))
                out += sorted(keep, key=lambda x: str(x[1]).lower())[:MAX_UNPACKED]
            else:
                out.append((path, name))   # nothing playable inside: the archive itself, as a file
        return out

    async def _with_subtitles(self, got: list, ctx) -> list[MediaItem]:
        """💬 Ticked subtitle files are burned into their video; any left over come as files.
        Subtitles found inside an archive weren't ticked by anyone: they come as files (use /subs)."""
        videos = [name for path, name in got if kind_for_path(path) == "video"]
        subs = [name for path, name in got if is_subtitle(path) and "_unpacked" not in path.parent.name]
        pairs = match(videos, subs)
        where = {name: path for path, name in got}
        used = set(pairs.values())
        attach = ctx.job is not None and (ctx.job.payload or {}).get("sub_style") == "attach"
        if pairs and ctx.job is not None:   # 📜 for the caption: which languages came along
            ctx.job.payload["subs_langs"] = sorted({language_of(s) for s in pairs.values()} - {None})
        lang = (ctx.job.payload or {}).get("sub_lang") if ctx.job is not None else None
        if lang:   # 📜 subtitles inside the video itself (MKV tracks): used like a separate file
            for path, name in got:
                if kind_for_path(path) == "video" and name not in pairs:
                    inner = await extract(ctx, path, lang)
                    if inner is not None:
                        key = Path(f"{Path(name.name).stem}.{lang}.srt")
                        where[key], pairs[name] = inner, key
            if pairs and ctx.job is not None:
                ctx.job.payload["subs_langs"] = sorted({language_of(s) for s in pairs.values()} - {None})
        items, finds = [], []   # finds: per video, its fingerprint for 💬 Find subtitles (None: already has some)
        for path, name in got:
            if kind_for_path(path) == "video" and name not in pairs:
                fp = await asyncio.to_thread(movie_hash, path)
                finds.append({"hash": fp, "name": pretty(Path(name.name).stem)})
            elif kind_for_path(path) == "video":
                finds.append(None)
            if name in pairs and attach:   # 📎 the subtitle file goes right after its video
                items.append(MediaItem(path, "video"))
                sub = pairs[name]
                items.append(as_file(where[sub], Path(sub.name).stem.rsplit(".", 1)[0] if language_of(sub)
                                     else Path(name.name).stem, language_of(sub), outdir=path.parent))
                continue
            if name in pairs:
                log.info("Torrent: burning subtitles into file %d", [n for _, n in got].index(name) + 1)
                if ctx.report is not None:
                    await ctx.report("processing")
                items.append(await burn(ctx, path, where[pairs[name]]))
            elif is_subtitle(path) and name in used:
                continue
            else:
                items.append(MediaItem(path, kind_for_path(path) or "document"))
        if ctx.job is not None and finds:   # all None = every video already has subtitles (logged at delivery)
            ctx.job.payload["find_subs"] = finds
        return items

    def __init__(self, seedr):
        self.seedr = seedr

    def matches(self, url: str) -> bool:
        parts = path_parts(url)
        return host_in(url, "seedr.cc") and len(parts) == 2 and parts[0] == "folder" and parts[1].isdigit()

    def normalize(self, url: str) -> str:
        return url

    async def fetch(self, url: str, workdir: Path, ctx) -> FetchResult:
        folder_id = int(path_parts(url)[1])
        if folder_id == 0:   # ♻️ it was sent from Telegram's copy (Seedr skipped) and that copy is gone
            raise NotFound("torrent copy no longer on Telegram")
        try:
            title = ""
            with contextlib.suppress(Exception):
                title = pretty(await self.seedr.folder_name(folder_id))
            files = await self.seedr.all_files(folder_id)
            cap = ctx.settings.max_fetch_bytes
            chosen = (ctx.job.payload or {}).get("files") if ctx.job is not None else None
            if chosen:   # 📋 the boss picked these (in this order)
                by_id = {int(f["folder_file_id"]): f for f in files}
                picked = [by_id[i] for i in chosen if i in by_id and 0 < int(by_id[i].get("size") or 0) <= cap]
            else:
                picked = pick_files(files, cap)
            if not picked:
                biggest = max((int(f.get("size") or 0) for f in files), default=0)
                log.info("Torrent: nothing in it fits (biggest file %s)", human_size(biggest))
                if biggest > cap:
                    raise TooLarge(biggest, message=f"🏴‍☠️ That torrent's files are bigger than {human_size(cap)}, "
                                                    "too big to send on Telegram.")
                raise NotFound("torrent has no files")
            total = sum(int(f["size"]) for f in picked)
            if ctx.more_time is not None:
                ctx.more_time(120 + total / SLOW_BYTES_PER_S)
            log.info("Torrent: downloading %d file(s), %s, from Seedr", len(picked), human_size(total))
            await ctx.report("downloading")
            got, done = [], 0   # (path on the Pi, its name in the torrent)
            workdir.mkdir(parents=True, exist_ok=True)
            for i, f in enumerate(picked, 1):
                suffix = Path(f["name"]).suffix.lower()
                if not re.fullmatch(r"\.[a-z0-9]{1,5}", suffix):
                    suffix = ""
                dest = workdir / f"part{i:02d}{suffix}"
                link = await self.seedr.file_url(f["folder_file_id"])

                async def on_progress(pct, size=int(f["size"]), before=done):
                    if ctx.progress is not None and total:
                        await ctx.progress((before + size * pct / 100) * 100 / total)
                await self.seedr.download(link, dest, on_progress, total=int(f["size"]))
                done += int(f["size"])
                got.append((dest, Path(f["name"])))
                log.info("Torrent: file %d of %d is here", i, len(picked))
            items = await self._with_subtitles(await self._unpacked(got, ctx), ctx)
            caption = f"🏴‍☠️ <b>{html.escape(line(title or 'torrent'))}</b>"
            langs = (ctx.job.payload or {}).get("subs_langs") if ctx.job is not None else None
            if langs is not None:   # 📜 this one comes with subtitles (burned in or as a file)
                caption += " · 📜 " + ("/".join(x.upper() for x in langs) if langs else "subs")
            return FetchResult(items, caption, "torrent")
        finally:
            with contextlib.suppress(Exception):
                await self.seedr.delete("folder", folder_id)
                log.info("Torrent: deleted from Seedr")
