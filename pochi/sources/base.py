"""Shared pieces for site sources."""
from __future__ import annotations

import asyncio
import logging
from pathlib import Path
from typing import Awaitable, Callable
from urllib.parse import urlsplit

from ..core.errors import NotFound, ToolFailed
from ..core.models import FetchResult, JobContext, MediaItem, kind_for_path
from ..engines import gallerydl, ytdlp
from ..engines.common import EngineOutput, finish
from ..text.captions import caption_who

log = logging.getLogger(__name__)

RETRY_DELAY_S = 10
EngineCall = Callable[[Path], Awaitable[EngineOutput]]


def host_of(url: str) -> str:
    h = (urlsplit(url).hostname or "").lower()
    for p in ("www.", "m.", "mobile.", "web."):
        if h.startswith(p):
            h = h[len(p):]
    return h


def host_in(url: str, *hosts: str) -> bool:
    h = host_of(url)
    return any(h == x or h.endswith("." + x) for x in hosts)


def path_parts(url: str) -> list[str]:
    return [p for p in urlsplit(url).path.split("/") if p]


def why(err: Exception, n: int = 200) -> str:
    """The most useful line of a tool error, for the log (never shown to users)."""
    detail = getattr(err, "log_detail", "") or str(err)
    lines = [ln.strip() for ln in detail.splitlines() if ln.strip()]
    errors = [ln for ln in lines if "error" in ln.lower()]
    line = (errors or lines or [type(err).__name__])[-1]
    return line[:n]


def items_from(output: EngineOutput) -> list[MediaItem]:
    return [MediaItem(p, kind_for_path(p)) for p in output.files]  # type: ignore[arg-type]


def first_info(output: EngineOutput) -> dict:
    return output.info[0] if output.info else {}


async def run_with_fallback(ctx: JobContext, primary: EngineCall, fallback: EngineCall | None) -> EngineOutput:
    """Primary engine; one retry after RETRY_DELAY_S for network-looking failures; then the fallback."""
    try:
        return await primary(ctx.workdir / "a")
    except ToolFailed as e:
        err: Exception = e
        if e.network:
            log.info("Network-looking failure (%s), retrying once in %ss", why(e), RETRY_DELAY_S)
            await asyncio.sleep(RETRY_DELAY_S)
            try:
                return await primary(ctx.workdir / "a2")
            except (ToolFailed, NotFound) as e2:
                err = e2
    except NotFound as e:
        err = e
    if fallback is None:
        raise err
    log.info("Primary engine failed (%s: %s); trying fallback", type(err).__name__, why(err))
    return await fallback(ctx.workdir / "b")


def ytdlp_call(ctx: JobContext, url: str, cookies: Path | None = None,
               impersonate: str | None = None, quick: bool = False) -> EngineCall:
    async def call(outdir: Path) -> EngineOutput:
        return await ytdlp.download(ctx.runner, url, outdir, cookies=cookies, timeout=ctx.settings.timeout_engine_s,
                                    max_bytes=ctx.settings.max_fetch_bytes, fit_bytes=ctx.settings.squeeze_to_bytes,
                                    cap_bytes=ctx.settings.max_upload_bytes,
                                    impersonate=impersonate, on_progress=getattr(ctx, "progress", None), quick=quick)
    return call


def gallerydl_call(ctx: JobContext, url: str, cookies: Path | None = None) -> EngineCall:
    async def call(outdir: Path) -> EngineOutput:
        return await gallerydl.download(ctx.runner, url, outdir, cookies=cookies,
                                        timeout=ctx.settings.timeout_engine_s)
    return call


def existing(path: Path) -> Path | None:
    return path if path.exists() else None


class BaseSource:
    name = "base"
    style = "other"            # caption style key (text/captions.py PLATFORM_STYLES)
    engine = "yt-dlp"          # "yt-dlp" | "gallery-dl"
    fallback: str | None = None
    cookie_site: str | None = None   # use <secrets>/<site>.cookies.txt for both engines when it exists
    impersonate = False              # yt-dlp: look like Chrome (needs curl_cffi) for sites that block bots

    def matches(self, url: str) -> bool:  # pragma: no cover - overridden
        return False

    def normalize(self, url: str) -> str:
        return url

    def caption(self, output: EngineOutput) -> str:
        info = first_info(output)
        who = info.get("uploader") or info.get("uploader_id") or info.get("channel")
        title = info.get("title") or info.get("description")
        return caption_who(self.style, who, title)

    def caption_for(self, output: EngineOutput, url: str) -> str:
        """Hook for sources that also need the link to build their caption."""
        return self.caption(output)

    def _call(self, engine: str, ctx: JobContext, url: str) -> EngineCall:
        cookies = existing(ctx.settings.cookie_path(self.cookie_site)) if self.cookie_site else None
        if engine == "yt-dlp":
            imp = "chrome" if self.impersonate and ytdlp.impersonation_available() else None
            return ytdlp_call(ctx, url, cookies, imp)
        return gallerydl_call(ctx, url, cookies)

    async def fetch(self, url: str, workdir: Path, ctx: JobContext) -> FetchResult:
        url = self.normalize(url)
        await ctx.report("downloading")
        fb = self._call(self.fallback, ctx, url) if self.fallback else None
        out = await run_with_fallback(ctx, self._call(self.engine, ctx, url), fb)
        return FetchResult(items_from(out), self.caption_for(out, url), self.name)


__all__ = ["BaseSource", "run_with_fallback", "items_from", "host_in", "path_parts", "finish", "existing"]
