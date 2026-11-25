"""Anything else: try yt-dlp."""
from __future__ import annotations

from ..text.captions import GENERIC
from .base import BaseSource


class Generic(BaseSource):
    name, label, engine = "generic", GENERIC, "yt-dlp"

    def matches(self, url: str) -> bool:
        return url.lower().startswith(("http://", "https://"))
