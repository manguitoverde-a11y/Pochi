"""4chan media files (i.4cdn.org) via plain HTTP."""
from __future__ import annotations

from pathlib import Path

from ..core.errors import Unsupported
from ..core.models import FetchResult, JobContext, MediaItem, kind_for_path
from ..text.captions import CHAN, build_caption
from .base import BaseSource, host_in, path_parts


class Chan(BaseSource):
    name, label = "chan", CHAN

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
        board = f"/{parts[0]}/" if len(parts) > 1 else None
        return FetchResult([MediaItem(path, kind)], build_caption(CHAN, board), self.name)
