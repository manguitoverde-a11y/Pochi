"""Pure parsing helpers for bot messages (no aiogram)."""
from __future__ import annotations

import re
from typing import Literal

_CMD = re.compile(r"^/(trim|convert|audio|subs)(?:@\w+)?(?:\s+(.*))?$", re.IGNORECASE | re.DOTALL)


def parse_media_command(text: str | None) -> tuple[Literal["trim", "convert", "audio", "subs"], str] | None:
    m = _CMD.match((text or "").strip())
    if not m:
        return None
    return m.group(1).lower(), (m.group(2) or "").strip()  # type: ignore[return-value]


def media_target_error(has_video: bool) -> str | None:
    from ..text.messages import NO_VIDEO_TO_EDIT
    return None if has_video else NO_VIDEO_TO_EDIT


_ANY_CMD = re.compile(r"^/([A-Za-z0-9_]{1,32})(?:@\w+)?(?:\s|$)")


def command_name(text: str | None) -> str | None:
    """'/Stats@PochiBot hi' -> 'stats'; None when the message isn't a command."""
    m = _ANY_CMD.match(text or "")
    return m.group(1).lower() if m else None


def audio_source(urls: list[str], *, own_video: bool, reply_video: bool, reply_urls: list[str]) -> str | None:
    """What /audio should use: links after the command, then a video it's on or replies to,
    then links in the message it replies to. None: nothing to work with (show how to use it)."""
    if urls:
        return "links"
    if own_video:
        return "own_video"
    if reply_video:
        return "reply_video"
    if reply_urls:
        return "reply_links"
    return None


_TIME = re.compile(r"^(?:(\d+):)?(\d+)(?::(\d+))?$")
LIVE_MAX_S, LIVE_MIN_S = 210, 5      # 3:30 fits Telegram's normal 50 MB
LIVE_BIG_MAX_S = 45 * 60              # 🚀 Big files (2 GB): a live can run 45 minutes


def live_max_text(max_s: int) -> str:
    """210 -> '3:30', 2700 -> '45 min' (for the messages)."""
    return f"{max_s // 60} min" if max_s % 60 == 0 else f"{max_s // 60}:{max_s % 60:02d}"


def _seconds(token: str) -> int | None:
    m = _TIME.match(token)
    if not m:
        return None
    parts = [int(p) for p in m.groups() if p is not None]
    total = 0
    for p in parts:
        total = total * 60 + p
    return total


_BARE_LINK = re.compile(r"^(?:www\.)?[a-z0-9-]+(?:\.[a-z0-9-]+)*\.[a-z]{2,}(?:/\S*)?$", re.I)


def _as_link(token: str) -> str | None:
    """A link, with https:// added when Telegram shows it bare ('www.tiktok.com/@x/live')."""
    if token.lower().startswith(("http://", "https://")):
        return token
    if _BARE_LINK.match(token) and ("/" in token or token.lower().startswith("www.")):
        return "https://" + token
    return None


def parse_live(args: str, max_s: int = LIVE_MAX_S) -> tuple[str, int]:
    """'/live <link> [m:ss]' -> (link, seconds), at most max_s (3:30, or 45 min with 🚀 Big files)."""
    from ..text import messages as M
    LIVE_USAGE = M.LIVE_USAGE.format(max=live_max_text(max_s))
    url, seconds = None, max_s
    for token in (args or "").split():
        if url is None and (link := _as_link(token)):
            url = link
        elif (s := _seconds(token)) is not None:
            seconds = s
        else:
            raise ValueError(LIVE_USAGE)
    if url is None or seconds < LIVE_MIN_S:
        raise ValueError(LIVE_USAGE)
    return url, min(seconds, max_s)


LABEL_USAGE = ("Use /label site emoji name, e.g. /label vimeo.com 🟦 Vimeo\n"
               "or /label vimeo.com off to remove it.")


def parse_label(args: str) -> tuple[str, str | None, str | None]:
    """'/label vimeo.com 🟦 Vimeo' -> ('vimeo.com', '🟦', 'Vimeo'); '... off' -> (domain, None, None)."""
    from urllib.parse import urlparse
    parts = (args or "").split()
    if len(parts) < 2:
        raise ValueError(LABEL_USAGE)
    raw = parts[0]
    host = urlparse(raw if "://" in raw else "https://" + raw).hostname or ""
    host = host.lower().removeprefix("www.")
    if "." not in host:
        raise ValueError(LABEL_USAGE)
    if len(parts) == 2 and parts[1].lower() == "off":
        return host, None, None
    if len(parts) < 3:
        raise ValueError(LABEL_USAGE)
    return host, parts[1], " ".join(parts[2:])[:25]
