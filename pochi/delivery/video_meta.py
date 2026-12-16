"""What goes with a video upload so Telegram shows its length, its shape and a preview right away."""
from __future__ import annotations

from ..core.models import MediaItem


def video_kwargs(item: MediaItem) -> dict:
    """Keyword arguments for send_video / InputMediaVideo (thumbnail is a path; the sender uploads it)."""
    if item.kind != "video":
        return {}
    out = {k: getattr(item, k) for k in ("duration", "width", "height") if getattr(item, k)}
    if item.thumb is not None and item.thumb.exists():
        out["thumbnail"] = item.thumb
    out["supports_streaming"] = True   # plays while it loads (the file is fast start)
    return out
