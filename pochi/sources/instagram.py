"""Instagram posts, reels and stories via gallery-dl, always through the Instagram guard.

First without cookies (her account isn't used), then with her account only if the post needs it."""
from __future__ import annotations

import logging

from pathlib import Path

from ..browsers import ua_for_cookies
from ..core.errors import Unsupported, UserFacingError
from ..guards.session import detect_rate_limit
from ..core.models import FetchResult, JobContext
from ..engines import gallerydl
from ..text.captions import caption
from .base import BaseSource, existing, first_info, host_in, items_from, path_parts

_KINDS = {"p": "p", "reel": "reel", "reels": "reel", "tv": "tv"}


log = logging.getLogger(__name__)

def instagram_caption(user: str | None, description: str | None, story: bool) -> str:
    """Posts: 📸 Post • @user + the description. Stories: 📸 Story • @user."""
    if story:
        return caption("instagram_story", handle=user)
    return caption("instagram", handle=user, text=description)


class Instagram(BaseSource):
    name = "instagram"
    style = "instagram"
    engine = "gallery-dl"

    def matches(self, url: str) -> bool:
        return host_in(url, "instagram.com", "instagr.am")

    def normalize(self, url: str) -> str:
        parts = path_parts(url)
        base = "https://www.instagram.com/"
        if parts[:1] == ["share"]:
            return base + "/".join(parts) + "/"
        if parts[:1] == ["stories"] and len(parts) >= 2:
            return base + "/".join(parts[:3]) + "/"
        for i, seg in enumerate(parts[:-1]):
            if seg in _KINDS:
                return f"{base}{_KINDS[seg]}/{parts[i + 1]}/"
        return base + "/".join(parts) + ("/" if parts else "")

    @staticmethod
    def is_downloadable(url: str) -> bool:
        parts = path_parts(url)
        return bool(parts) and (parts[0] in ("share", "stories") or any(s in _KINDS for s in parts[:-1]))

    @staticmethod
    async def _run(ctx: JobContext, url: str, outdir: Path, cookies: Path | None):
        return await gallerydl.run_raw(ctx.runner, url, outdir, cookies=cookies,
                                       user_agent=ua_for_cookies(cookies) or ctx.settings.ig_user_agent,
                                       sleep_request="1.2-2.5", timeout=ctx.settings.timeout_engine_s,
                                       retries=0)   # 🔁 a "no" is read (inspect) and rested on, never re-asked

    async def fetch(self, url: str, workdir: Path, ctx: JobContext) -> FetchResult:
        url = self.normalize(url)
        if not self.is_downloadable(url):
            raise Unsupported("instagram url is not a post, reel or story")
        keys = []
        if path_parts(url)[0] == "share":
            url = self.normalize(await ctx.ig_guard.resolve_share(url, ctx.http,
                                                                  cookies=existing(ctx.settings.ig_cookies)))
            if not self.is_downloadable(url):
                raise Unsupported("share link did not resolve to a post")
            keys.append(url)
        guard, cookies = ctx.ig_guard, existing(ctx.settings.ig_cookies)
        await guard.begin_job(account=False)
        try:
            await ctx.report("downloading")
            out = None
            if cookies is None or await guard.stranger_ok() or not await guard.account_ready():
                # 1. like a stranger visiting: no cookies, so her account isn't used at all
                log.info("instagram: trying without the account")
                res = await self._run(ctx, url, workdir / "a", None)
                try:
                    out = gallerydl.result_to_output(res, workdir / "a")
                except UserFacingError:
                    if cookies is None:
                        await guard.inspect(res.stderr, account=False)   # rests; or asks the boss for cookies
                        raise
                    if detect_rate_limit(res.stderr):   # Instagram tells strangers to wait a lot: not a rest
                        await guard.stranger_told_to_wait()
            if out is None:
                # 2. only if it has to: with her account (stops here if ⏸️ paused, logged out or out of today's budget)
                await guard.use_account()
                log.info("instagram: trying with the account")
                res = await self._run(ctx, url, workdir / "b", cookies)
                await guard.inspect(res.stderr)   # a warning pauses the account on the spot
                out = gallerydl.result_to_output(res, workdir / "b")
        finally:
            await guard.end_request()
        info = first_info(out)
        who = info.get("username") or info.get("owner_username")
        caption = instagram_caption(who, info.get("description"), story="/stories/" in url)
        return FetchResult(items_from(out), caption, self.name, keys)
