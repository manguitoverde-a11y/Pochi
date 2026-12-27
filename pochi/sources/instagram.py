"""Instagram posts, reels and stories via gallery-dl, always through the Instagram guard. No fallback."""
from __future__ import annotations

from pathlib import Path

from ..browsers import ua_for_cookies
from ..core.errors import Unsupported
from ..core.models import FetchResult, JobContext
from ..engines import gallerydl
from ..text.captions import caption
from .base import BaseSource, existing, first_info, host_in, items_from, path_parts

_KINDS = {"p": "p", "reel": "reel", "reels": "reel", "tv": "tv"}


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

    async def fetch(self, url: str, workdir: Path, ctx: JobContext) -> FetchResult:
        url = self.normalize(url)
        if not self.is_downloadable(url):
            raise Unsupported("instagram url is not a post, reel or story")
        keys = []
        if path_parts(url)[0] == "share":
            url = self.normalize(await ctx.ig_guard.resolve_share(url, ctx.http))
            if not self.is_downloadable(url):
                raise Unsupported("share link did not resolve to a post")
            keys.append(url)
        await ctx.ig_guard.begin_job()
        try:
            await ctx.report("downloading")
            outdir = workdir / "a"
            res = await gallerydl.run_raw(ctx.runner, url, outdir, cookies=existing(ctx.settings.ig_cookies),
                                          user_agent=ua_for_cookies(existing(ctx.settings.ig_cookies)) or ctx.settings.ig_user_agent, sleep_request="1.2-2.5",
                                          timeout=ctx.settings.timeout_engine_s,
                                          retries=0)   # 🔁 a "no" is read (inspect) and rested on, never re-asked
            await ctx.ig_guard.inspect(res.stderr)  # stdout lists file paths
            out = gallerydl.result_to_output(res, outdir)
        finally:
            await ctx.ig_guard.end_request()
        info = first_info(out)
        who = info.get("username") or info.get("owner_username")
        caption = instagram_caption(who, info.get("description"), story="/stories/" in url)
        return FetchResult(items_from(out), caption, self.name, keys)
