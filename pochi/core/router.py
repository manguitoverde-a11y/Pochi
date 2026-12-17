"""URL → Source. First match wins; generic is last."""
from __future__ import annotations

from typing import Sequence

from ..core.errors import Unsupported


class Router:
    def __init__(self, sources: Sequence):
        self.sources = list(sources)

    def route(self, url: str):
        for s in self.sources:
            if s.matches(url):
                return s
        raise Unsupported("no source matched")

    def by_name(self, name: str):
        for s in self.sources:
            if s.name == name:
                return s
        raise KeyError(name)


def default_router(seedr=None) -> Router:
    from ..sources.chan import Chan
    from ..sources.erome import Erome
    from ..sources.facebook import Facebook
    from ..sources.generic import Generic
    from ..sources.instagram import Instagram
    from ..sources.reddit import Reddit
    from ..sources.tiktok import TikTok
    from ..sources.torrent import Torrent
    from ..sources.twitch_clips import TwitchClips
    from ..sources.twitter import Twitter
    from ..sources.youtube import YouTube
    return Router([Instagram(), Twitter(), YouTube(), TikTok(), Reddit(), Facebook(), Erome(), Chan(),
                   TwitchClips(), Torrent(seedr), Generic()])
