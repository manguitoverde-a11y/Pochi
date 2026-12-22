"""Sources that are just engine choice + URL patterns."""
from __future__ import annotations

import re
import time

import logging

from ..core.errors import NotFound, SiteCoolingDown, ToolFailed, Unsupported
from ..core.models import FetchResult
from ..engines import reddit_api
from ..guards.session import detect_rate_limit
from ..text.captions import caption, caption_who
from .base import (BaseSource, existing, first_info, gallerydl_call, host_in, items_from, run_with_fallback,
                   why, ytdlp_call)
from ..engines import ytdlp

log = logging.getLogger(__name__)
_SHOWABLE = ("video", "photo", "animation")



def reddit_caption(subreddit, title) -> str:
    """🟧 r/sub on the first line, the post title on the second."""
    return caption("reddit", name=f"r/{subreddit}" if subreddit else None, text=title)


class TikTok(BaseSource):
    """Videos via yt-dlp; photo posts (slideshows) via gallery-dl, which yt-dlp doesn't support."""
    name, style, engine, fallback = "tiktok", "tiktok", "yt-dlp", "gallery-dl"

    def matches(self, url):
        return host_in(url, "tiktok.com")

    def normalize(self, url):
        return url.split("?")[0]

    def caption(self, output):
        info = first_info(output)
        author = info.get("author") if isinstance(info.get("author"), dict) else {}
        who = info.get("uploader") or author.get("uniqueId") or info.get("author_name")
        return caption_who("tiktok", who, info.get("title") or info.get("desc"))

    def _result(self, out):
        return FetchResult(items_from(out), self.caption(out), self.name)

    async def fetch(self, url, workdir, ctx):
        url = self.normalize(url)
        await ctx.report("downloading")
        gdl = gallerydl_call(ctx, url)
        if "/photo/" in url:
            return self._result(await gdl(workdir / "b"))
        try:
            out = await run_with_fallback(ctx, ytdlp_call(ctx, url), None)
        except (Unsupported, NotFound, ToolFailed) as first:
            log.info("yt-dlp can't get this TikTok (%s); trying gallery-dl", why(first))
            try:
                return self._result(await gdl(workdir / "b"))
            except Unsupported:
                raise first from None
        if any(i.kind in _SHOWABLE for i in items_from(out)):
            return self._result(out)
        log.info("yt-dlp only got the music: this looks like a photo post; trying gallery-dl")
        try:
            return self._result(await gdl(workdir / "b"))
        except (Unsupported, NotFound, ToolFailed) as e:
            log.info("gallery-dl couldn't get the photos either (%s); sending the music", why(e))
            return self._result(out)


_R_SLASH = re.compile(r"(?:^|[\s(])r/([A-Za-z0-9_]+)")
_R_URL = re.compile(r"reddit\.com/r/([^/?#]+)", re.IGNORECASE)


def subreddit_of(info: dict, url: str) -> str | None:
    """v1's chain: the tools' fields, then 'r/name' text, then the link itself."""
    for key in ("subreddit", "subreddit_name", "channel_id"):
        v = info.get(key)
        if isinstance(v, str) and v.strip():
            return v.strip()
    for key in ("playlist_title", "playlist", "channel"):
        v = info.get(key)
        m = _R_SLASH.search(v) if isinstance(v, str) else None
        if m:
            return m.group(1)
    for page in (info.get("webpage_url"), url):
        m = _R_URL.search(page or "")
        if m:
            return m.group(1)
    return None


class Reddit(BaseSource):
    name, style, engine, fallback = "reddit", "reddit", "yt-dlp", "gallery-dl"
    cookie_site = "reddit"
    impersonate = True   # Reddit's "blocked by network security" check rejects non-browser clients

    def matches(self, url):
        return host_in(url, "reddit.com", "redd.it")

    def normalize(self, url):
        return url.split("?")[0]

    def caption(self, output):
        return self.caption_for(output, "")

    def caption_for(self, output, url):
        info = first_info(output)
        return reddit_caption(subreddit_of(info, url), info.get("title"))

    async def _stop_if_limited(self, ctx, e: Exception) -> None:
        """Reddit said 'too many requests' or blocked us: the other ways hit the same wall. Rest Reddit instead."""
        if detect_rate_limit(f"{why(e)} {getattr(e, 'stderr_tail', '')} {e}"):
            until = await ctx.sessions.rest(self.name)
            log.warning("Reddit is limiting us; leaving it alone until %s", time.strftime("%H:%M", time.localtime(until)))
            raise SiteCoolingDown(self.name, until, ctx.sessions.clock()) from None

    async def fetch(self, url, workdir, ctx):
        """Videos: yt-dlp (as Chrome). Images/galleries: Reddit's post data (as Chrome). Last: gallery-dl.
        If Reddit says to slow down, stop at once and rest it (links fail fast meanwhile)."""
        url = self.normalize(url)
        until = await ctx.sessions.resting(self.name)
        if until:
            raise SiteCoolingDown(self.name, until, ctx.sessions.clock())
        await ctx.report("downloading")
        cookies = existing(ctx.settings.cookie_path(self.cookie_site))
        imp = "chrome" if ytdlp.impersonation_available() else None
        try:
            out = await run_with_fallback(ctx, ytdlp_call(ctx, url, cookies, imp, quick=True), None)
            return FetchResult(items_from(out), self.caption_for(out, url), self.name)
        except (Unsupported, NotFound, ToolFailed) as first:
            await self._stop_if_limited(ctx, first)
            log.info("yt-dlp found no video (%s); reading the post's images", why(first))
        try:
            items, post = await reddit_api.fetch_post_media(url, workdir / "img", cookies,
                                                            ctx.settings.max_fetch_bytes)
            sub = post.get("subreddit") or subreddit_of({}, url)
            return FetchResult(items, reddit_caption(sub, post.get("title")), self.name)
        except (NotFound, ToolFailed) as second:
            await self._stop_if_limited(ctx, second)
            log.info("Reddit post data didn't work (%s); trying gallery-dl", why(second))
        try:
            out = await gallerydl_call(ctx, url, cookies)(workdir / "b")
        except (NotFound, ToolFailed) as third:
            await self._stop_if_limited(ctx, third)
            raise
        return FetchResult(items_from(out), self.caption_for(out, url), self.name)


class Facebook(BaseSource):
    name, style, engine = "facebook", "facebook", "yt-dlp"

    def matches(self, url):
        return host_in(url, "facebook.com", "fb.watch", "fb.com")

    def caption(self, output):
        info = first_info(output)   # v1: "post by <name>" (no @) and the description
        return caption_who("facebook", info.get("uploader") or info.get("channel"),
                             info.get("description") or info.get("title"))


class Erome(BaseSource):
    name, style, engine = "erome", "erome", "gallery-dl"

    def matches(self, url):
        return host_in(url, "erome.com")

    def caption(self, output):
        info = first_info(output)
        user = info.get("user") or info.get("uploader")
        return caption_who("erome", user,
                             info.get("description") or info.get("title"))
