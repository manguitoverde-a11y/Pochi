"""YouTube videos and Shorts via yt-dlp. Playlists and channels are not downloaded."""
from __future__ import annotations

from pathlib import Path
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from ..core.errors import Unsupported
from ..core.models import FetchResult, JobContext
from ..text.captions import YOUTUBE
from .base import BaseSource, host_in, path_parts


class YouTube(BaseSource):
    name = "youtube"
    label = YOUTUBE

    def matches(self, url: str) -> bool:
        return host_in(url, "youtube.com", "youtu.be", "youtube-nocookie.com")

    def normalize(self, url: str) -> str:
        p = urlsplit(url)
        q = [(k, v) for k, v in parse_qsl(p.query) if k in ("v", "t")]
        return urlunsplit((p.scheme or "https", p.netloc, p.path, urlencode(q), ""))

    @staticmethod
    def is_video(url: str) -> bool:
        parts = path_parts(url)
        if host_in(url, "youtu.be"):
            return bool(parts)
        if parts[:1] == ["watch"]:
            return "v=" in urlsplit(url).query
        return len(parts) >= 2 and parts[0] in ("shorts", "live", "embed")

    async def fetch(self, url: str, workdir: Path, ctx: JobContext) -> FetchResult:
        if not self.is_video(url):
            raise Unsupported("youtube url is not a single video")
        return await super().fetch(url, workdir, ctx)
