"""Sources that are just engine choice + URL patterns."""
from __future__ import annotations

import re

from ..text.captions import EROME, FACEBOOK, REDDIT, TIKTOK, build_caption, reddit_caption
from .base import BaseSource, first_info, host_in


class TikTok(BaseSource):
    name, label, engine, fallback = "tiktok", TIKTOK, "yt-dlp", "gallery-dl"

    def matches(self, url):
        return host_in(url, "tiktok.com")

    def normalize(self, url):
        return url.split("?")[0]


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
    name, label, engine, fallback = "reddit", REDDIT, "yt-dlp", "gallery-dl"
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


class Facebook(BaseSource):
    name, label, engine = "facebook", FACEBOOK, "yt-dlp"

    def matches(self, url):
        return host_in(url, "facebook.com", "fb.watch", "fb.com")

    def caption(self, output):
        info = first_info(output)   # v1: "post by <name>" (no @) and the description
        return build_caption(self.label, info.get("uploader") or info.get("channel"),
                             info.get("description") or info.get("title"))


class Erome(BaseSource):
    name, label, engine = "erome", EROME, "gallery-dl"

    def matches(self, url):
        return host_in(url, "erome.com")

    def caption(self, output):
        info = first_info(output)
        user = info.get("user") or info.get("uploader")
        return build_caption(self.label, f"@{user}" if user else None,
                             info.get("description") or info.get("title"))
