"""Pure parsing helpers for bot messages (no aiogram)."""
from __future__ import annotations

import re
from typing import Literal

_CMD = re.compile(r"^/(trim|convert)(?:@\w+)?(?:\s+(.*))?$", re.IGNORECASE | re.DOTALL)


def parse_media_command(text: str | None) -> tuple[Literal["trim", "convert"], str] | None:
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
