"""Twitch clips only. Every other Twitch URL (live, VODs) is unsupported."""
from __future__ import annotations

from pathlib import Path

from ..core.errors import Unsupported
from ..core.models import FetchResult, JobContext
from ..text.captions import TWITCH
from .base import BaseSource, host_in, path_parts


class TwitchClips(BaseSource):
    name, label = "twitch_clips", TWITCH

    def matches(self, url: str) -> bool:
        return host_in(url, "twitch.tv")

    @staticmethod
    def is_clip(url: str) -> bool:
        parts = path_parts(url)
        if host_in(url, "clips.twitch.tv"):
            return bool(parts)
        return len(parts) >= 3 and parts[1] == "clip"

    def normalize(self, url: str) -> str:
        return url.split("?")[0]

    async def fetch(self, url: str, workdir: Path, ctx: JobContext) -> FetchResult:
        if not self.is_clip(url):
            raise Unsupported("only twitch clips are supported")
        return await super().fetch(url, workdir, ctx)
