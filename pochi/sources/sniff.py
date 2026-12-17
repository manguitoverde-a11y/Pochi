"""🔎 Reading a page for video links, the way V1 did: the page's own video tag, then streams (m3u8, mpd),
then plain files (mp4, webm…), biggest-looking first. Only what's written in the page itself: players
that build their links with JavaScript later can't be seen this way."""
from __future__ import annotations

import html as htmllib
import re
from urllib.parse import urljoin, urlsplit

_META = re.compile(r"""<meta[^>]+(?:property|name)\s*=\s*["'](?:og:video(?::secure_url|:url)?|twitter:player:stream)["']"""
                   r"""[^>]*content\s*=\s*["']([^"']+)["']|<meta[^>]+content\s*=\s*["']([^"']+)["'][^>]*"""
                   r"""(?:property|name)\s*=\s*["'](?:og:video(?::secure_url|:url)?|twitter:player:stream)["']""",
                   re.I)
_ATTR = re.compile(r"""(?:src|href|data-src|file)\s*=\s*["']([^"']+\.(?:m3u8|mpd|mp4|webm|mov|m4v)(?:\?[^"']*)?)["']""",
                   re.I)
_ANY = re.compile(r"""https?:\\?/\\?/[^\s"'<>\\]+?\.(?:m3u8|mpd|mp4|webm|mov|m4v)(?:\?[^\s"'<>\\]*)?(?=["'\s<>\\]|$)""",
                  re.I)
_ADS = re.compile(r"doubleclick|googlesyndication|adservice|/ads?/|\bads\.|promo|preroll|advert", re.I)
_EXT = re.compile(r"\.(m3u8|mpd|mp4|webm|mov|m4v)(?:\?|$)", re.I)


def _clean(url: str, base: str) -> str | None:
    url = htmllib.unescape(url.replace("\\/", "/")).strip()
    if url.startswith(("blob:", "data:")):
        return None
    url = urljoin(base, url)
    if urlsplit(url).scheme not in ("http", "https") or _ADS.search(url) or not _EXT.search(url):
        return None
    return url


def _rank(url: str, meta: bool) -> tuple:
    ext = _EXT.search(url).group(1).lower()
    kind = 0 if meta else 1 if ext == "m3u8" else 2 if ext == "mpd" else 3
    height = max((int(n) for n in re.findall(r"(?<!\d)(2160|1440|1080|720|540|480|360|240)(?!\d)", url)), default=0)
    return kind, -height


def find_media(html: str, page_url: str, limit: int = 5) -> list[str]:
    found: dict[str, bool] = {}
    html = (html or "").replace("\\/", "/")   # links written inside scripts: https:\/\/cdn\/...
    for m in _META.finditer(html):
        u = _clean(m.group(1) or m.group(2), page_url)
        if u:
            found.setdefault(u, True)
    for rx in (_ATTR, _ANY):
        for m in rx.finditer(html):
            u = _clean(m.group(1) if rx is _ATTR else m.group(0), page_url)
            if u:
                found.setdefault(u, False)
    order = sorted(enumerate(found.items()), key=lambda x: (_rank(x[1][0], x[1][1]), x[0]))
    return [u for _, (u, _) in order][:limit]
