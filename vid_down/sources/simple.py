"""Sources that are just engine choice + URL patterns."""
from __future__ import annotations

from ..text.captions import EROME, FACEBOOK, REDDIT, TIKTOK, build_caption, reddit_caption
from .base import BaseSource, first_info, host_in


class TikTok(BaseSource):
    name, label, engine, fallback = "tiktok", TIKTOK, "yt-dlp", "gallery-dl"

    def matches(self, url):
        return host_in(url, "tiktok.com")

    def normalize(self, url):
        return url.split("?")[0]


class Reddit(BaseSource):
    name, label, engine, fallback = "reddit", REDDIT, "yt-dlp", "gallery-dl"
    cookie_site = "reddit"
    impersonate = True   # Reddit's "blocked by network security" check rejects non-browser clients

    def matches(self, url):
        return host_in(url, "reddit.com", "redd.it")

    def normalize(self, url):
        return url.split("?")[0]

    def caption(self, output):
        info = first_info(output)
        return reddit_caption(info.get("subreddit"), info.get("title"))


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
