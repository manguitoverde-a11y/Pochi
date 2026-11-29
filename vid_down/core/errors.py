"""User-facing error types. Each carries the exact text the user sees."""
from __future__ import annotations

import math

SITE_DISPLAY = {
    "instagram": "Instagram", "x": "X", "twitter": "X", "youtube": "YouTube", "tiktok": "TikTok",
    "reddit": "Reddit", "facebook": "Facebook", "erome": "Erome", "chan": "4chan",
    "twitch_clips": "Twitch", "generic": "That site",
}


def display(site: str) -> str:
    return SITE_DISPLAY.get(site, site.capitalize())


def human_size(n: int) -> str:
    """50_000_000 -> '50 MB', 1 GiB -> '1 GB' (decimal, like Telegram's limits)."""
    return f"{round(n / 1e9)} GB" if n >= 1e9 else f"{round(n / 1e6)} MB"


def bug_message(job_id: str) -> str:
    return f"Something broke on my side (job {job_id})."


class UserFacingError(Exception):
    user_message: str = "Something went wrong."

    def __init__(self, user_message: str | None = None, log_detail: str = ""):
        if user_message is not None:
            self.user_message = user_message
        self.log_detail = log_detail
        super().__init__(self.user_message if not log_detail else f"{self.user_message} | {log_detail}")


class Unsupported(UserFacingError):
    def __init__(self, detail: str = ""):
        super().__init__("I can't download from this link.", detail)


class NotFound(UserFacingError):
    def __init__(self, detail: str = ""):
        super().__init__("That post looks deleted, private, or region-locked.", detail)


class TooLarge(UserFacingError):
    def __init__(self, size: int, limit_mb: int = 50, message: str | None = None):
        self.size = size
        super().__init__(message or f"That file is over {limit_mb} MB, which is Telegram's limit for bots.",
                         f"size={size}")


class TimedOut(UserFacingError):
    def __init__(self, stage: str):
        self.stage = stage
        super().__init__("The site took too long. Try again later.", f"stage={stage}")


class SiteCoolingDown(UserFacingError):
    def __init__(self, site: str, until: float, now: float):
        self.site, self.until = site, until
        minutes = max(1, math.ceil((until - now) / 60))
        when = f"~{math.ceil(minutes / 60)} h" if minutes >= 120 else f"~{minutes} min"
        super().__init__(f"{display(site)} is cooling down, try again in {when}.", f"until={until:.0f}")


class SessionExpired(UserFacingError):
    def __init__(self, site: str, first_detection: bool = False):
        self.site, self.first_detection = site, first_detection
        super().__init__(f"{display(site)} is paused for now. The admin has been asked to fix it.")


class ToolFailed(UserFacingError):
    def __init__(self, tool: str, stderr_tail: str = "", network: bool = False):
        self.tool, self.stderr_tail, self.network = tool, stderr_tail, network
        super().__init__("The download failed. Try again later, or send a different link.",
                         f"{tool}: {stderr_tail}")


class InvalidInput(UserFacingError):
    def __init__(self, message: str):
        super().__init__(message)
