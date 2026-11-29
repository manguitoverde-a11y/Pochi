"""Map Telegram getFile errors to user messages (kept aiogram-free so it can be tested)."""
from __future__ import annotations

from ..core.errors import TooLarge, UserFacingError

DOWNLOAD_LIMIT_MB = 20


def map_download_error(text: str) -> UserFacingError | None:
    if "file is too big" in text.lower():
        return TooLarge(0, limit_mb=DOWNLOAD_LIMIT_MB)
    return None
