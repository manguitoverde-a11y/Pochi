"""Pure parsing helpers for bot messages (no aiogram)."""
from __future__ import annotations

import re
from typing import Literal

_CMD = re.compile(r"^/(trim|convert|audio)(?:@\w+)?(?:\s+(.*))?$", re.IGNORECASE | re.DOTALL)


def parse_media_command(text: str | None) -> tuple[Literal["trim", "convert", "audio"], str] | None:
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
