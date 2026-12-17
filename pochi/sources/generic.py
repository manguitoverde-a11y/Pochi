"""Anything else: yt-dlp first, then gallery-dl (e.g. Bunkr and other file/gallery hosts)."""
from __future__ import annotations

import logging
from pathlib import Path

from ..core.errors import NotFound, ToolFailed, Unsupported
from ..core.netguard import ensure_public
from ..core.models import FetchResult, JobContext
from ..engines import gallerydl, ytdlp
from ..text.captions import caption_for_url
from .base import BaseSource, first_info, items_from, run_with_fallback, why
from .sniff import find_media

log = logging.getLogger(__name__)
# Unknown galleries can be huge: take at most 10 files and skip any single file over 1 GB.
GALLERY_CAPS = ["--range", "1-10", "--filesize-max", "1000M"]
PAGE_MAX_BYTES = 3_000_000   # the page scan reads at most this much of a page


class Generic(BaseSource):
    name, style, engine = "generic", "other", "yt-dlp"

    def matches(self, url: str) -> bool:
        return url.lower().startswith(("http://", "https://"))

    def caption_for(self, output, url: str) -> str:
        """Styled by the site's address (Vimeo, Bluesky, Kick, a /label the boss added, or 🛸 domain)."""
        info = first_info(output)
        who = info.get("uploader") or info.get("channel") or info.get("uploader_id") or info.get("artist")
        return caption_for_url(url, who=who, text=info.get("title") or info.get("description"))

    async def fetch(self, url: str, workdir: Path, ctx: JobContext) -> FetchResult:
        await ctx.report("downloading")
        try:
            out = await run_with_fallback(ctx, self._call("yt-dlp", ctx, url), None)
        except (Unsupported, NotFound, ToolFailed) as first:
            log.info("yt-dlp can't get this link (%s); trying gallery-dl", why(first))
            try:
                out = await gallerydl.download(ctx.runner, url, workdir / "b", extra=GALLERY_CAPS,
                                               timeout=ctx.settings.timeout_engine_s)
            except Unsupported:
                out = await self._scan_page(url, workdir, ctx)
                if out is None:
                    raise first from None
        return FetchResult(items_from(out), self.caption_for(out, url), self.name)

    async def _scan_page(self, url: str, workdir: Path, ctx: JobContext):
        """🔎 Last try (like V1): read the page and download the best video link written in it."""
        try:
            page = await ctx.http.get_text(url, timeout=15, max_bytes=PAGE_MAX_BYTES)
        except Exception as e:
            log.info("Page scan: couldn't read the page (%s)", why(e))
            return None
        links = find_media(page, url)
        if not links:
            log.info("Page scan: no video links in the page")
            return None
        log.info("Page scan: found %d video link(s), trying the best", len(links))
        for i, link in enumerate(links[:3], 1):
            try:
                await ensure_public(link)
                out = await ytdlp.download(ctx.runner, link, workdir / f"s{i}", headers={"Referer": url},
                                           timeout=ctx.settings.timeout_engine_s,
                                           max_bytes=ctx.settings.max_fetch_bytes)
            except Exception as e:
                log.info("Page scan: link %d didn't work (%s)", i, why(e))
                continue
            if out.files:
                log.info("Page scan: got it from link %d", i)
                return out
        return None
