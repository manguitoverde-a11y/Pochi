"""One plain-words reason per failure, for the console's '<== Failed' line."""
from __future__ import annotations

from .errors import (InstagramResting, InvalidInput, NotFound, SessionExpired, SiteCoolingDown, TelegramRefused, TimedOut, ToolFailed,
                     TooLarge, Unsupported, display)


def _last_error_line(text: str) -> str:
    lines = [ln.strip() for ln in (text or "").splitlines() if ln.strip()]
    errors = [ln for ln in lines if "error" in ln.lower()]
    return ((errors or lines or [""])[-1])[:160]


def describe_failure(e: BaseException) -> str:
    if isinstance(e, Unsupported):
        return "link or site not supported"
    if isinstance(e, NotFound):
        return "post deleted, private or region-locked"
    if isinstance(e, TimedOut):
        return f"took too long ({e.stage})"
    if isinstance(e, ToolFailed):
        return f"{e.tool} failed: {_last_error_line(e.stderr_tail)}".rstrip(": ")
    if isinstance(e, TooLarge):
        return "file too big"
    if isinstance(e, InstagramResting):
        return "Instagram account paused"
    if isinstance(e, SiteCoolingDown):
        return f"{display(e.site)} is cooling down"
    if isinstance(e, SessionExpired):
        return f"{display(e.site)} session expired (send new cookies with /cookies)"
    if isinstance(e, InvalidInput):
        return "bad input from the user"
    if isinstance(e, TelegramRefused):
        return f"Telegram refused the file: {e.log_detail}"
    return type(e).__name__


def session_alert(site: str, ig_paused: str | None = None) -> str:
    """⚠️ The boss's note the first time a site's login stops working."""
    if site == "instagram" and ig_paused == "auto":
        return ("🚨 Instagram warned her account, so I paused it on the spot ⏸️\n"
                "Public posts still come without it; posts that need a login get a sweet \"try later\".\n"
                "When things are calm (a few days): send fresh cookies with /cookies, then ▶️ Resume IG account "
                "in /settings.")
    return f"⚠️ {display(site)} session expired. Send a new cookies.txt with /cookies (as a document)."
