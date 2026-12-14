"""X / Twitter: gallery-dl, yt-dlp fallback, both with the X cookie file. Session death pauses X."""
from __future__ import annotations

from pathlib import Path

from ..core.errors import SessionExpired, Unsupported
from ..core.models import FetchResult, JobContext
from ..engines import gallerydl, ytdlp
from ..engines.common import EngineOutput, finish
from ..guards.session import detect_session_death
from ..text.captions import caption_who
from .base import BaseSource, existing, first_info, host_in, items_from, path_parts, run_with_fallback

SITE = "x"


class Twitter(BaseSource):
    name = "twitter"
    style = "x"

    def matches(self, url: str) -> bool:
        return host_in(url, "x.com", "twitter.com", "fxtwitter.com", "vxtwitter.com", "fixupx.com")

    def normalize(self, url: str) -> str:
        parts = path_parts(url)
        if len(parts) >= 3 and parts[1] == "status":
            return f"https://x.com/{parts[0]}/status/{parts[2]}"
        return url

    async def _check(self, ctx: JobContext, text: str) -> None:
        if detect_session_death(SITE, text):
            changed = await ctx.sessions.mark_needs_cookies(SITE)
            raise SessionExpired(SITE, first_detection=changed)

    async def fetch(self, url: str, workdir: Path, ctx: JobContext) -> FetchResult:
        url = self.normalize(url)
        if "/status/" not in url:
            raise Unsupported("x url is not a post")
        if await ctx.sessions.needs_cookies(SITE):
            raise SessionExpired(SITE)
        cookies = existing(ctx.settings.x_cookies)
        await ctx.report("downloading")

        async def primary(outdir: Path) -> EngineOutput:
            res = await gallerydl.run_raw(ctx.runner, url, outdir, cookies=cookies,
                                          timeout=ctx.settings.timeout_engine_s)
            await self._check(ctx, res.stderr)
            return gallerydl.result_to_output(res, outdir)

        async def fallback(outdir: Path) -> EngineOutput:
            outdir.mkdir(parents=True, exist_ok=True)
            limit = ctx.settings.max_fetch_bytes
            cmd = ytdlp.build_command(url, outdir, cookies=cookies, max_bytes=limit,
                                      fit_bytes=ctx.settings.squeeze_to_bytes,
                                      cap_bytes=ctx.settings.max_upload_bytes)
            res = await ctx.runner.run(cmd,
                                       timeout=ctx.settings.timeout_engine_s, stage="download")
            await self._check(ctx, res.stderr)
            ytdlp.check_skipped_for_size(res, limit)
            return finish("yt-dlp", res, outdir)

        out = await run_with_fallback(ctx, primary, fallback)
        return FetchResult(items_from(out), self.caption(out), self.name)

    def caption(self, output: EngineOutput) -> str:
        info = first_info(output)
        author = info.get("author") if isinstance(info.get("author"), dict) else {}
        who = author.get("name") or info.get("uploader_id") or info.get("uploader")
        title = info.get("content") or info.get("description") or info.get("title")
        return caption_who("x", who, title)
