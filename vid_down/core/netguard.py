"""Refuse links that point at the home network or the bot's own machine (router, NAS, localhost...)."""
from __future__ import annotations

import asyncio
import ipaddress
import socket
from typing import Awaitable, Callable
from urllib.parse import urlsplit

from .errors import InvalidInput

LOCAL_MESSAGE = "I can't download from addresses on a private or local network."
LOCAL_SUFFIXES = (".local", ".lan", ".home", ".internal", ".localdomain", ".home.arpa")

Resolver = Callable[[str], Awaitable[list[str]]]


async def system_resolve(host: str) -> list[str]:
    infos = await asyncio.get_running_loop().getaddrinfo(host, None, type=socket.SOCK_STREAM)
    return [info[4][0] for info in infos]


def _is_local_ip(text: str) -> bool:
    try:
        ip = ipaddress.ip_address(text.split("%")[0])
    except ValueError:
        return False
    if isinstance(ip, ipaddress.IPv6Address) and ip.ipv4_mapped:
        ip = ip.ipv4_mapped
    return not ip.is_global or ip.is_multicast


async def ensure_public(url: str, resolve: Resolver = system_resolve) -> None:
    host = (urlsplit(url).hostname or "").lower().rstrip(".")
    if not host:
        return
    if host == "localhost" or host.endswith(".localhost") or host.endswith(LOCAL_SUFFIXES) or _is_local_ip(host):
        raise InvalidInput(LOCAL_MESSAGE)
    try:
        addresses = await asyncio.wait_for(resolve(host), timeout=10)
    except (OSError, asyncio.TimeoutError, UnicodeError):
        return   # can't resolve: the downloader will fail with its own clear error
    if any(_is_local_ip(a) for a in addresses):
        raise InvalidInput(LOCAL_MESSAGE)
