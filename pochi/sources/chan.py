"""4chan media files (i.4cdn.org) via plain HTTP, captioned like v1 with the original file name and the
thread title. A file link doesn't say which thread it's from, so we ask 4chan's public API: the number
in the file name is its upload time (milliseconds in older names, microseconds in current 16-digit
ones), so only threads alive at that moment are checked."""
from __future__ import annotations

import asyncio
import html
import logging
import re
import time
from pathlib import Path

from ..core.errors import Unsupported
from ..core.models import FetchResult, JobContext, MediaItem, kind_for_path
from ..text.captions import chan_caption
from .base import BaseSource, host_in, path_parts

log = logging.getLogger(__name__)

API = "https://a.4cdn.org"
HEADERS = {"User-Agent": "Mozilla/5.0"}
API_DELAY_S = 1.0       # 4chan's API rules: at most one request per second
LOOKUP_BUDGET_S = 20.0  # give up on the thread title after this long
MAX_THREADS = 15


def upload_seconds(tim: int) -> float:
    """1788619288635123 (µs) or 1788619288635 (ms) -> 1788619288.6 (unix seconds)."""
    s = float(tim)
    while s > 1e11:   # no real unix time in seconds is this big until the year 5138
        s /= 1000
    return s


def candidate_threads(catalog: list, tim: int) -> list[dict]:
    """Threads that existed when the file was posted; ones whose catalog entry already has it come first."""
    posted = upload_seconds(tim)
    hits, alive = [], []
    for page in catalog or []:
        for t in page.get("threads", []):
            if any(p.get("tim") == tim for p in [t, *t.get("last_replies", [])]):
                hits.append(t)
            elif t.get("time", 0) <= posted <= t.get("last_modified", 0) + 1:
                alive.append(t)
    return hits + alive


def find_post(thread: dict, tim: int) -> dict | None:
    return next((p for p in thread.get("posts", []) if p.get("tim") == tim), None)


def thread_title(thread: dict) -> str | None:
    posts = thread.get("posts") or []
    if not posts:
        return None
    op = posts[0]
    if op.get("sub"):
        return html.unescape(op["sub"])
    text = re.sub(r"<br\s*/?>", " ", op.get("com", ""))
    text = html.unescape(re.sub(r"<[^>]+>", "", text)).strip()
    return text or None


async def lookup(ctx: JobContext, board: str, tim: int) -> tuple[str | None, str | None]:
    """-> (original file name, thread title), or (None, None) if not found in time."""
    deadline = time.monotonic() + LOOKUP_BUDGET_S
    try:
        catalog = await ctx.http.get_json(f"{API}/{board}/catalog.json", timeout=10, headers=HEADERS)
        candidates = candidate_threads(catalog, tim)
        if not candidates:
            log.info("4chan: no live thread was active then on /%s/ (it was probably archived or deleted); "
                     "captioning with the board only", board)
            return None, None
        log.info("4chan: checking %d thread(s) on /%s/ for the original name and title",
                 min(len(candidates), MAX_THREADS), board)
        for t in candidates[:MAX_THREADS]:
            preview = {"posts": [t, *t.get("last_replies", [])]}
            post = find_post(preview, tim)
            if post is None:
                if time.monotonic() + API_DELAY_S > deadline:
                    break
                await asyncio.sleep(API_DELAY_S)
                full = await ctx.http.get_json(f"{API}/{board}/thread/{t['no']}.json", timeout=10, headers=HEADERS)
                post, preview = find_post(full, tim), full
            if post is not None:
                name = f"{html.unescape(post.get('filename', ''))}{post.get('ext', '')}" or None
                return name, thread_title(preview)
        log.info("4chan: the file wasn't in the threads checked; captioning with the board only")
    except asyncio.CancelledError:
        raise
    except Exception as e:
        log.info("4chan thread lookup failed (%s); captioning with the board only", type(e).__name__)
    return None, None


class Chan(BaseSource):
    name = "chan"

    def matches(self, url: str) -> bool:
        return host_in(url, "i.4cdn.org", "is2.4chan.org")

    def normalize(self, url: str) -> str:
        return url.split("?")[0]

    async def fetch(self, url: str, workdir: Path, ctx: JobContext) -> FetchResult:
        url = self.normalize(url)
        parts = path_parts(url)
        name = parts[-1] if parts else ""
        kind = kind_for_path(Path(name))
        if not kind:
            raise Unsupported("not a media file")
        await ctx.report("downloading")
        path = await ctx.http.download(url, workdir / "a" / name, timeout=ctx.settings.timeout_engine_s,
                                       max_bytes=ctx.settings.max_upload_bytes)
        board = parts[0] if len(parts) > 1 else None
        original, title = None, None
        stem = Path(name).stem
        if board and stem.isdigit():
            original, title = await lookup(ctx, board, int(stem))
            if title:
                log.info("4chan: found the thread for %s", name)
        return FetchResult([MediaItem(path, kind)], chan_caption(original or name, board, title), self.name)
