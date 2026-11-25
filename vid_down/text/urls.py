"""Find links in a message."""
from __future__ import annotations

import re
from typing import Sequence

_URL = re.compile(r"https?://[^\s<>\"']+", re.IGNORECASE)
_TRAIL = ".,;:!?)]}>'\""
_PAIRS = {")": "(", "]": "[", "}": "{"}


def _trim(url: str) -> str:
    while url and url[-1] in _TRAIL:
        ch = url[-1]
        if ch in _PAIRS and url.count(_PAIRS[ch]) >= url.count(ch):
            break  # balanced, part of the URL
        url = url[:-1]
    return url


def extract_urls(text: str | None, entity_urls: Sequence[str] = ()) -> list[str]:
    found = [_trim(m.group(0)) for m in _URL.finditer(text or "")]
    found += [u for u in entity_urls if u and u.lower().startswith(("http://", "https://"))]
    seen, out = set(), []
    for u in found:
        if len(u) > len("https://") and u not in seen:
            seen.add(u)
            out.append(u)
    return out
