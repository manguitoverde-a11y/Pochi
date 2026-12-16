"""📲 Inline mode, the parts that don't need Telegram: which link each offered result stands for, the job a
picked result becomes, and putting the finished file into the inline message. Telegram glue: routes_inline.py.

How it works: someone types "@pochi <link>" in any chat. Pochi offers results; picking one posts a
placeholder there "via @pochi". She downloads it like any other link, in their own Pochi chat (Telegram only
lets a bot put a file into an inline message once it's on Telegram), shows her progress in the placeholder,
and finally swaps the placeholder for the video."""
from __future__ import annotations

import re
import secrets
import time
from collections import OrderedDict

from ..core.models import Job, new_job_id
from ..text.urls import extract_urls

_BARE = re.compile(r"(?<![\w@./])((?:[a-z0-9-]+\.)+[a-z]{2,}/\S+)", re.I)


def find_link(text: str | None) -> str | None:
    """The link in what they typed after @pochi (https:// added if they left it out)."""
    urls = extract_urls(text or "")
    if urls:
        return urls[0]
    m = _BARE.search(text or "")
    return f"https://{m.group(1)}" if m else None


class InlinePicks:
    """Offered results → (link, audio), for 15 minutes, claimable once and only by the person who typed it."""
    TTL = 15 * 60
    MAX = 500

    def __init__(self, clock=time.time):
        self.clock = clock
        self._items: OrderedDict[str, tuple[int, str, bool, float]] = OrderedDict()

    def __len__(self) -> int:
        return len(self._items)

    def add(self, user_id: int, url: str, audio: bool) -> str:
        token = secrets.token_urlsafe(9)
        self._items[token] = (user_id, url, audio, self.clock())
        while len(self._items) > self.MAX:
            self._items.popitem(last=False)
        return token

    def take(self, token: str, user_id: int) -> tuple[str, bool] | None:
        item = self._items.get(token)
        if item is None or item[0] != user_id:
            return None
        del self._items[token]
        uid, url, audio, at = item
        if self.clock() - at > self.TTL:
            return None
        return url, audio


def inline_job(user_id: int, url: str, inline_id: str, audio: bool, site: str) -> Job:
    """A picked result becomes a normal link job, run in their own Pochi chat; its status shows in the placeholder."""
    payload = {"url": url, "audio": True, "inline": inline_id} if audio else {"url": url, "inline": inline_id}
    return Job(id=new_job_id(), user_id=user_id, chat_id=user_id, message_id=0, kind="link", payload=payload,
               site=site)


async def finish_inline(api, job: Job, files: list, caption: str | None) -> None:
    """The placeholder becomes the first file (an inline message holds one). The rest are in their Pochi chat."""
    if not files:
        return
    extra = len(files) - 1
    cap = (caption or "") + (f"\n\n➕ +{extra} more in my chat" if extra else "")
    await api.edit_inline_media(job.payload["inline"], files[0].kind, files[0].file_id, cap.strip())


def button_data(kind: str, token: str) -> str:
    """The ⏳ button on a placeholder: tapping it starts the download if Telegram didn't report the pick."""
    return f"inline:go:{kind}:{token}"


def parse_button(data: str) -> tuple[str, str] | None:
    parts = (data or "").split(":")
    if len(parts) == 4 and parts[:2] == ["inline", "go"] and parts[2] in ("v", "a"):
        return parts[2], parts[3]
    return None
