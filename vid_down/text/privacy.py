"""Links users send are never stored or logged in full: only the site stays."""
from __future__ import annotations

import hashlib
import re

# Bump when captions change, so links cached with old captions are downloaded again once.
CACHE_VERSION = 4   # 4: captions are HTML now (3: drop files cached before the image-format check)

_LINK = re.compile(r"(https?://[^/\s'\"<>]+)/[^\s'\"<>]*", re.IGNORECASE)


def scrub_links(text: str) -> str:
    """'https://www.reddit.com/r/x/comments/1' -> 'https://www.reddit.com/...'"""
    return _LINK.sub(r"\1/...", text) if text else text


def cache_key(normalized_url: str) -> str:
    """One-way fingerprint of a link, so repeat links hit the cache without the link being stored."""
    return hashlib.sha256(f"v{CACHE_VERSION}|{normalized_url}".encode("utf-8")).hexdigest()
