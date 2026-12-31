"""User-facing error types. Each carries the exact text the user sees."""
from __future__ import annotations

import math

from ..text import messages as M

SITE_DISPLAY = {
    "instagram": "Instagram", "x": "X", "twitter": "X", "youtube": "YouTube", "tiktok": "TikTok",
    "reddit": "Reddit", "facebook": "Facebook", "erome": "Erome", "chan": "4chan",
    "twitch_clips": "Twitch", "generic": "That site", "torrent": "Torrent",
}


def display(site: str) -> str:
    return SITE_DISPLAY.get(site, site.capitalize())


def short(site: str) -> str:
    """Persona name: 'Insta' for Instagram, otherwise the normal name."""
    return M.SHORT_SITE.get(site, display(site))


def human_size(n: int) -> str:
    """50_000_000 -> '50 MB', 1 GiB -> '1 GB' (decimal, like Telegram's limits)."""
    return f"{round(n / 1e9)} GB" if n >= 1e9 else f"{round(n / 1e6)} MB"


def bug_message(job_id: str) -> str:
    return M.BUG.format(job_id=job_id)


class UserFacingError(Exception):
    user_message: str = "Something went wrong."

    def __init__(self, user_message: str | None = None, log_detail: str = ""):
        if user_message is not None:
            self.user_message = user_message
        self.log_detail = log_detail
        super().__init__(self.user_message if not log_detail else f"{self.user_message} | {log_detail}")


class Unsupported(UserFacingError):
    def __init__(self, detail: str = ""):
        super().__init__(M.UNSUPPORTED, detail)


class NotFound(UserFacingError):
    def __init__(self, detail: str = ""):
        super().__init__(M.NOT_FOUND, detail)


def exact_size(n: int) -> str:
    """2_134_000_000 -> '2.13 GB', 312_400_000 -> '312 MB': the real size, for 'this one was...'."""
    return f"{n / 1e9:.2f} GB" if n >= 1e9 else f"{round(n / 1e6)} MB"


class TooLarge(UserFacingError):
    def __init__(self, size: int, limit_mb: int = 50, message: str | None = None):
        self.size = size
        text = message or M.TOO_BIG.format(limit=limit_mb)
        if size >= 1_000_000:   # say the real size: a torrent listed as 1.7 GB can arrive bigger
            text += "\n" + M.REAL_SIZE.format(size=exact_size(size))
        super().__init__(text, f"size={size}")


class TimedOut(UserFacingError):
    def __init__(self, stage: str, minutes: float | None = None):
        self.stage = stage
        mins = max(1, math.ceil(minutes)) if minutes else 1
        super().__init__(M.TIMED_OUT.format(mins=mins), f"stage={stage}")


class SiteCoolingDown(UserFacingError):
    def __init__(self, site: str, until: float, now: float):
        self.site, self.until = site, until
        minutes = max(1, math.ceil((until - now) / 60))
        wait = f"{math.ceil(minutes / 60)}h" if minutes >= 120 else f"{minutes}m"
        super().__init__(M.COOLING_DOWN.format(site=short(site), wait=wait), f"until={until:.0f}")


class SessionExpired(UserFacingError):
    def __init__(self, site: str, first_detection: bool = False):
        self.site, self.first_detection = site, first_detection
        super().__init__(M.SITE_PAUSED.format(site=short(site)))


class InstagramResting(UserFacingError):
    """⏸️ The link needs her Instagram account, and the account is paused: the friend hears why, sweetly."""
    def __init__(self):
        super().__init__(M.IG_RESTING)


class ToolFailed(UserFacingError):
    def __init__(self, tool: str, stderr_tail: str = "", network: bool = False):
        self.tool, self.stderr_tail, self.network = tool, stderr_tail, network
        super().__init__(M.DOWNLOAD_FAILED,
                         f"{tool}: {stderr_tail}")


class TelegramRefused(UserFacingError):
    """Telegram rejected an upload for good (bad file, odd format) even after the fallbacks."""

    def __init__(self, reason: str):
        super().__init__(M.TELEGRAM_REFUSED, reason)


class InvalidInput(UserFacingError):
    def __init__(self, message: str):
        super().__init__(message)
