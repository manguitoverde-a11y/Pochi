"""🎮 Discord: which links get a fixed preview, and the fixer sites that give Discord a working one.
Only links to a single post: a profile or home page previews fine (or not at all) either way."""
from __future__ import annotations

import re
from dataclasses import dataclass
from urllib.parse import parse_qsl, urlsplit, urlunsplit

MAX_LINKS = 5
LABEL_MAX = 80


@dataclass(frozen=True)
class Site:
    name: str
    hosts: tuple[str, ...]        # the site's own domains (subdomains included)
    fixers: tuple[str, ...]       # fixer domains, best first
    post: re.Pattern              # the path of a single post
    keep_sub: tuple[str, ...] = ()   # subdomains that stay (clips.twitch.tv -> clips.fxtwitch.tv)
    keep_query: tuple[str, ...] = ()   # query parts that name the post (facebook.com/watch/?v=...)


SITES = (
    Site("X", ("x.com", "twitter.com"), ("fixupx.com", "fxtwitter.com", "vxtwitter.com"),
         re.compile(r"^/[^/]+/status/\d+")),
    Site("TikTok", ("tiktok.com",), ("tnktok.com", "vxtiktok.com"), re.compile(r"^/@[^/]+/(video|photo)/\d+")),
    Site("Instagram", ("instagram.com",), ("kkinstagram.com", "instagramez.com"),
         re.compile(r"^/(p|reel|reels|tv)/[^/]+")),
    Site("Reddit", ("reddit.com",), ("rxddit.com", "vxreddit.com"), re.compile(r"^/r/[^/]+/comments/")),
    Site("Bluesky", ("bsky.app",), ("fxbsky.app", "bskx.app"), re.compile(r"^/profile/[^/]+/post/")),
    Site("Threads", ("threads.net", "threads.com"), ("fixthreads.net",), re.compile(r"^/@[^/]+/post/")),
    Site("Twitch", ("twitch.tv",), ("fxtwitch.tv",), re.compile(r"^/([^/]+/clip/)?[A-Za-z0-9_-]+$"),
         keep_sub=("clips",)),
    Site("Pixiv", ("pixiv.net",), ("phixiv.net",), re.compile(r"^(/[a-z]{2})?/artworks/\d+")),
    Site("Facebook", ("facebook.com",), ("facebookez.com",),
         re.compile(r"^/(reel/\d+|watch/?$|[^/]+/videos/(?:[^/]+/)?\d+|[^/]+/posts/)"), keep_query=("v",)),
    Site("Tumblr", ("tumblr.com",), ("tpmblr.com",), re.compile(r"^/[^/]+/\d+")),
)

SHORT = {"vm.tiktok.com", "vt.tiktok.com", "fb.watch"}   # share links: opened first to find the real post
_FACEBOOK_SHORT = re.compile(r"^/share/")
_REDDIT_SHORT = re.compile(r"^/r/[^/]+/s/")

_LINK = re.compile(r"https?://[^\s<>|]+", re.I)
_SPOILER = re.compile(r"\|\|.*?\|\|", re.S)
_TRAIL = ".,!?;:'\"*_~`"


def _host(url: str) -> str:
    return (urlsplit(url).hostname or "").lower()


def _site(url: str) -> tuple[Site, str] | None:
    """The site and the subdomain the link used ('' for none, www, m, mobile, old)."""
    host = _host(url)
    for site in SITES:
        for domain in site.hosts:
            if host == domain or host.endswith("." + domain):
                return site, host[: -len(domain)].rstrip(".")
    return None


def site_of(url: str) -> str | None:
    found = _site(url)
    return found[0].name if found else None


def needs_opening(url: str) -> bool:
    path, site = urlsplit(url).path, site_of(url)
    return (_host(url) in SHORT or (site == "Reddit" and bool(_REDDIT_SHORT.match(path)))
            or (site == "Facebook" and bool(_FACEBOOK_SHORT.match(path))))


def _tidy(link: str) -> str:
    while link and (link[-1] in _TRAIL or (link[-1] == ")" and link.count(")") > link.count("("))):
        link = link[:-1]
    return link


def find_links(text: str, limit: int = MAX_LINKS) -> list[str]:
    """Links in a message, in order, each once. Not the ones the person hid: <link> (Discord's 'no preview')
    or inside a ||spoiler||."""
    hidden = [m.span() for m in _SPOILER.finditer(text or "")]
    found: list[str] = []
    for m in _LINK.finditer(text or ""):
        start, end = m.span()
        if any(a <= start < b for a, b in hidden):
            continue
        if start > 0 and text[start - 1] == "<":
            continue
        link = _tidy(m.group(0))
        if link and link not in found:
            found.append(link)
        if len(found) >= limit:
            break
    return found


def candidates(url: str) -> list[str]:
    """The fixed versions of a post's link, best first. [] for anything that isn't a single post."""
    found = _site(url)
    if not found:
        return []
    site, sub = found
    parts = urlsplit(url)
    if not site.post.match(parts.path):
        return []
    if site.name == "Twitch" and sub not in site.keep_sub and "/clip/" not in parts.path:
        return []   # twitch.tv/name is a channel, not a clip
    prefix = f"{sub}." if sub in site.keep_sub else ""
    query = "&".join(f"{k}={v}" for k, v in parse_qsl(parts.query) if k in site.keep_query)
    if site.keep_query and site.post.match(parts.path).group(0).startswith("/watch") and not query:
        return []   # facebook.com/watch without a video number is the Watch home page
    return [urlunsplit(("https", prefix + fixer, parts.path, query, "")) for fixer in site.fixers]


def label(url: str) -> str:
    """What the reply shows: the original link, without https://, www. or the tracking bits."""
    parts = urlsplit(url)
    host = (parts.hostname or "").removeprefix("www.")
    text = host + parts.path.rstrip("/")
    return text if len(text) <= LABEL_MAX else text[: LABEL_MAX - 1] + "…"
