"""🏴‍☠️ What's inside a torrent before downloading it, and asking for only some files.

The magnet link only has the torrent's ID. Public caches keep torrents' info files by that ID, over a normal
web link, so Pochi can read the file list without ever joining the swarm. Whatever comes back is checked:
its fingerprint must equal the magnet's ID, or it's thrown away. A magnet can then ask for only some files
with the standard `so=` part (BEP 53)."""
from __future__ import annotations

import asyncio
import base64
import hashlib
import logging
import re
import urllib.request
from urllib.parse import parse_qs

log = logging.getLogger(__name__)

CACHES = ("https://itorrents.org/torrent/{HASH}.torrent",
          "https://torrage.info/torrent.php?h={HASH}",
          "https://btcache.me/torrent/{HASH}")
MAX_BYTES = 10_000_000


def info_hash(magnet: str) -> str | None:
    for xt in parse_qs(magnet.split("?", 1)[-1]).get("xt", []):
        m = re.fullmatch(r"urn:btih:([0-9a-fA-F]{40}|[A-Za-z2-7]{32})", xt.strip())
        if m:
            h = m.group(1)
            return h.lower() if len(h) == 40 else base64.b32decode(h.upper()).hex()
    return None


class _Bad(Exception):
    pass


def _decode(data: bytes, i: int, spans: dict):
    """bencode, keeping where the top-level 'info' value sits (its bytes are the fingerprint)."""
    c = data[i:i + 1]
    if c == b"i":
        end = data.index(b"e", i)
        return int(data[i + 1:end]), end + 1
    if c == b"l":
        out, i = [], i + 1
        while data[i:i + 1] != b"e":
            v, i = _decode(data, i, {})
            out.append(v)
        return out, i + 1
    if c == b"d":
        out, i = {}, i + 1
        while data[i:i + 1] != b"e":
            k, i = _decode(data, i, {})
            start = i
            v, i = _decode(data, i, {})
            out[k] = v
            if k == b"info":
                spans["info"] = (start, i)
        return out, i + 1
    if c.isdigit():
        colon = data.index(b":", i)
        n = int(data[i:colon])
        return data[colon + 1:colon + 1 + n], colon + 1 + n
    raise _Bad("not bencode")


def parse_torrent(data: bytes, expected_hash: str) -> list[dict] | None:
    """[{index, path, size}] in the torrent's own order, or None if it isn't that torrent."""
    try:
        spans: dict = {}
        top, _ = _decode(data, 0, spans)
        if not isinstance(top, dict) or "info" not in spans:
            return None
        a, b = spans["info"]
        if hashlib.sha1(data[a:b]).hexdigest() != expected_hash.lower():
            return None
        info = top[b"info"]
        name = info.get(b"name", b"torrent").decode(errors="replace")
        if b"files" not in info:
            return [{"index": 0, "path": name, "size": int(info.get(b"length", 0))}]
        return [{"index": i, "path": "/".join(p.decode(errors="replace") for p in f[b"path"]),
                 "size": int(f[b"length"])} for i, f in enumerate(info[b"files"])]
    except (_Bad, ValueError, KeyError, IndexError, TypeError, AttributeError):
        return None


def http_get(url: str, timeout: float = 10) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (Pochi)"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read(MAX_BYTES)


async def file_list(magnet: str, get=http_get, caches=CACHES) -> list[dict] | None:
    h = info_hash(magnet)
    if not h:
        return None
    for i, pattern in enumerate(caches, 1):
        url = pattern.replace("{HASH}", h.upper()).replace("{hash}", h)
        try:
            data = await asyncio.to_thread(get, url, 10)
        except Exception:
            continue
        files = parse_torrent(data, h)
        if files:
            log.info("Torrent: file list found (%d files, cache %d)", len(files), i)
            return files
    log.info("Torrent: no cache has its file list, Seedr will get the whole torrent")
    return None


def _ranges(indexes: list[int]) -> str:
    out, nums = [], sorted(set(indexes))
    start = prev = nums[0]
    for n in nums[1:] + [None]:
        if n is not None and n == prev + 1:
            prev = n
            continue
        out.append(str(start) if start == prev else f"{start}-{prev}")
        if n is not None:
            start = prev = n
    return ",".join(out)


def select(magnet: str, indexes: list[int]) -> str:
    """The magnet asking for only these files (so=0-2,5)."""
    base = re.sub(r"&so=[^&]*", "", magnet)
    return base + "&so=" + _ranges(indexes) if indexes else base
