"""Reddit image posts and galleries, read from Reddit's own post data.

yt-dlp only handles Reddit *videos*, and gallery-dl gets "blocked by network security". So for images we ask
reddit.com for the post's JSON while looking like Chrome (curl_cffi, installed with yt-dlp[curl-cffi]) and
with the Reddit cookies, then download the images in gallery order."""
from __future__ import annotations

import asyncio
import http.cookiejar
import logging
import re
from pathlib import Path
from urllib.parse import urlsplit

from ..core.errors import NotFound, ToolFailed, TooLarge
from ..core.models import MediaItem

log = logging.getLogger(__name__)

JSON_URL = "https://www.reddit.com/comments/{id}.json?raw_json=1"
MAX_ITEMS = 20
TIMEOUT_S = 30
# Ask like a browser loading an <img>, not like opening the link as a page: opened as a page, i.redd.it
# answers with Reddit's image viewer (a web page) instead of the picture.
IMAGE_HEADERS = {"Accept": "image/jpeg,image/png,image/webp,image/gif,image/*;q=0.8",
                 "Sec-Fetch-Dest": "image", "Sec-Fetch-Mode": "no-cors", "Sec-Fetch-Site": "cross-site",
                 "Referer": "https://www.reddit.com/"}
_ID = re.compile(r"/comments/([a-z0-9]+)", re.IGNORECASE)
_IMAGE_EXT = (".jpg", ".jpeg", ".png", ".webp", ".gif")


def post_id(url: str) -> str | None:
    m = _ID.search(url or "")
    if m:
        return m.group(1)
    parts = urlsplit(url or "")
    host = (parts.hostname or "").lower()
    segs = [s for s in parts.path.split("/") if s]
    if host in ("redd.it", "www.redd.it") and segs:
        return segs[0]
    return None


def media_from_post(post: dict) -> list[tuple[str, str]]:
    """[(url, kind)] in the order Reddit shows them. kind: photo | video | animation."""
    if post.get("crosspost_parent_list"):
        post = post["crosspost_parent_list"][0]
    meta = post.get("media_metadata") or {}
    if post.get("is_gallery") and meta:
        order = [i.get("media_id") for i in (post.get("gallery_data") or {}).get("items", [])] or list(meta)
        out = []
        for mid in order:
            m = meta.get(mid) or {}
            if m.get("status", "valid") != "valid":
                continue
            s = m.get("s") or {}
            if s.get("mp4"):
                out.append((s["mp4"], "video"))
            elif s.get("u"):
                out.append((s["u"], "photo"))
            elif s.get("gif"):
                out.append((s["gif"], "animation"))
        return out
    url = post.get("url_overridden_by_dest") or post.get("url") or ""
    path = urlsplit(url).path.lower()
    if path.endswith(_IMAGE_EXT):
        return [(url, "animation" if path.endswith(".gif") else "photo")]
    return []


def _ext(url: str, kind: str) -> str:
    if kind == "video":
        return ".mp4"
    ext = Path(urlsplit(url).path).suffix.lower()
    return ext if ext in _IMAGE_EXT else ".jpg"


class CurlFetcher:
    """Looks like Chrome to Reddit (TLS fingerprint + headers) and sends the Reddit cookies."""

    def __init__(self, cookies: Path | None):
        from curl_cffi import requests as creq   # imported lazily: optional dependency
        self.session = creq.Session(impersonate="chrome")
        if cookies is not None and cookies.exists():
            jar = http.cookiejar.MozillaCookieJar(str(cookies))
            jar.load(ignore_discard=True, ignore_expires=True)
            for c in jar:
                self.session.cookies.set(c.name, c.value, domain=c.domain)

    def final_url(self, url: str) -> str:
        return str(self.session.get(url, timeout=TIMEOUT_S, allow_redirects=True).url)

    def get_json(self, url: str):
        r = self.session.get(url, timeout=TIMEOUT_S)
        if r.status_code in (403, 404):
            raise NotFound(f"reddit HTTP {r.status_code}")
        r.raise_for_status()
        return r.json()

    def download(self, url: str, dest: Path, max_bytes: int) -> Path:
        dest.parent.mkdir(parents=True, exist_ok=True)
        r = self.session.get(url, timeout=TIMEOUT_S * 4, headers=IMAGE_HEADERS)
        r.raise_for_status()
        if len(r.content) > max_bytes:
            raise TooLarge(len(r.content))
        dest.write_bytes(r.content)
        return dest


def make_fetcher(cookies: Path | None):
    return CurlFetcher(cookies)


async def fetch_post_media(url: str, outdir: Path, cookies: Path | None, max_bytes: int):
    """→ (items, post data). NotFound if the post has no images; ToolFailed if Reddit can't be reached."""
    try:
        fetcher = make_fetcher(cookies)
        pid = post_id(url) or post_id(await asyncio.to_thread(fetcher.final_url, url))
        if not pid:
            raise NotFound("not a reddit post link")
        data = await asyncio.to_thread(fetcher.get_json, JSON_URL.format(id=pid))
        post = data[0]["data"]["children"][0]["data"]
        media = media_from_post(post)[:MAX_ITEMS]
        if not media:
            raise NotFound("reddit post has no images")
        items = []
        for n, (murl, kind) in enumerate(media, 1):
            dest = outdir / f"{pid}_{n:02d}{_ext(murl, kind)}"
            await asyncio.to_thread(fetcher.download, murl, dest, max_bytes)
            items.append(MediaItem(dest, kind))
        log.info("Reddit: got %d image(s) from the post data", len(items))
        return items, post
    except (NotFound, TooLarge):
        raise
    except ImportError:
        raise ToolFailed("reddit-api", "curl_cffi is not installed") from None
    except Exception as e:   # network errors, blocks, unexpected JSON
        raise ToolFailed("reddit-api", f"{type(e).__name__}: {e}") from None
