"""Delivery planning (albums of ≤10, caption on the first) and retrying sends. No aiogram here."""
from __future__ import annotations

import asyncio
import logging
from contextvars import ContextVar
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Awaitable, Callable, Literal, Protocol, TypeVar

from ..core.errors import TelegramRefused
from ..core.models import FetchResult, MediaItem

log = logging.getLogger(__name__)

T = TypeVar("T")
ALBUM_MAX = 10
PHOTO_DOC_THRESHOLD = 10 * 1024 * 1024
GROUPABLE = ("photo", "video")

# Blur photos/videos until tapped, for people who turned it on in /settings. Set per job by the pipeline.
spoiler_var: ContextVar[bool] = ContextVar("spoiler", default=False)


def spoiler_kwargs(kind: str) -> dict:
    """Telegram can blur photos, videos and GIFs (not files or audio)."""
    return {"has_spoiler": True} if spoiler_var.get() and kind in ("photo", "video", "animation") else {}


@dataclass
class SentFile:
    kind: str        # video | photo | animation | audio | document
    file_id: str
    message_id: int | None = None   # where it landed (for the Share button); not stored in the cache
    size: int | None = None         # bytes, as Telegram reports it (for the 📱 WhatsApp? button)


SLOW_UPLOAD_BPS = 150_000   # ~1.2 Mbps: a slow home upload, so big files never time out halfway


def send_timeout(settings, nbytes: int) -> float:
    """How long an upload may take: the usual limit, more for big files (🚀)."""
    return max(settings.timeout_send_s, 60 + nbytes / SLOW_UPLOAD_BPS)


def whatsapp_rows(files: list[SentFile], limit: int) -> list | None:
    """🚀 One big video (over what WhatsApp plays inline): a button that explains how to share it."""
    if len(files) != 1 or files[0].kind not in ("video", "document") or not files[0].size:
        return None
    if files[0].size <= limit:
        return None
    from ..text import messages as M
    return [[(M.WHATSAPP_BUTTON, "wa:info")]]


class TransientSendError(Exception):
    def __init__(self, retry_after: float | None = None, detail: str = ""):
        super().__init__(detail or f"transient send error (retry_after={retry_after})")
        self.retry_after = retry_after


class PermanentSendError(Exception):
    def __init__(self, reason: str):
        super().__init__(reason)
        self.reason = reason


class TelegramApi(Protocol):
    async def send_group(self, chat_id: int, items: list[MediaItem], caption: str | None) -> list[SentFile]: ...
    async def send_one(self, chat_id: int, item: MediaItem, caption: str | None,
                       as_document: bool = False) -> SentFile: ...
    async def send_cached_group(self, chat_id: int, files: list[SentFile], caption: str | None) -> None: ...
    async def send_cached_one(self, chat_id: int, file: SentFile, caption: str | None) -> None: ...
    async def send_text(self, chat_id: int, text: str, reply_to: int | None = None, html: bool = False) -> int: ...
    async def edit_text(self, chat_id: int, message_id: int, text: str, buttons=None) -> None: ...
    async def delete(self, chat_id: int, message_id: int) -> None: ...
    async def send_chat_action(self, chat_id: int, action: str) -> None: ...
    async def download_file(self, file_id: str, dest: Path) -> Path: ...


@dataclass
class SendStep:
    kind: Literal["group", "one"]
    items: list[Any]                # MediaItem for fresh sends, SentFile for cached ones
    caption: str | None
    as_document: bool = False


def _plan(entries: list[tuple[Any, str, bool]], caption: str | None) -> list[SendStep]:
    """entries: (item, kind, as_document). Groupable kinds are batched; others are sent alone, after."""
    groupable = [e for e in entries if e[1] in GROUPABLE and not e[2]]
    singles = [e for e in entries if not (e[1] in GROUPABLE and not e[2])]
    steps: list[SendStep] = []
    for i in range(0, len(groupable), ALBUM_MAX):
        chunk = [e[0] for e in groupable[i:i + ALBUM_MAX]]
        steps.append(SendStep("group" if len(chunk) > 1 else "one", chunk, None))
    for item, _kind, as_doc in singles:
        steps.append(SendStep("one", [item], None, as_doc))
    if steps:
        steps[0].caption = caption
    return steps


def plan_sends(items: list[MediaItem], caption: str,
               photo_doc_threshold: int = PHOTO_DOC_THRESHOLD) -> list[SendStep]:
    entries = []
    for it in items:
        as_doc = it.kind == "photo" and Path(it.path).stat().st_size > photo_doc_threshold
        entries.append((it, it.kind, as_doc))
    return _plan(entries, caption)


def plan_cached(files: list[SentFile], caption: str) -> list[SendStep]:
    return _plan([(f, f.kind, False) for f in files], caption)


async def with_retries(fn: Callable[[], Awaitable[T]], attempts: int = 3,
                       sleep: Callable[[float], Awaitable[None]] | None = asyncio.sleep) -> T:
    delays = [2, 4, 8]
    for n in range(attempts):
        try:
            return await fn()
        except TransientSendError as e:
            if n == attempts - 1:
                raise
            await sleep(e.retry_after if e.retry_after is not None else delays[n])  # type: ignore[misc]
    raise AssertionError("unreachable")


async def _send_one(api: TelegramApi, chat_id: int, item: MediaItem, caption: str | None,
                    as_document: bool) -> SentFile:
    try:
        return await with_retries(lambda: api.send_one(chat_id, item, caption, as_document=as_document))
    except PermanentSendError as e:
        if item.kind != "photo" or as_document:
            raise
        # Telegram's photo rules (width + height <= 10000, aspect ratio <= 20) reject some big images.
        log.warning("Telegram refused %s as a photo (%s); sending it as a file", item.path.name, e.reason[:120])
        return await with_retries(lambda: api.send_one(chat_id, item, caption, as_document=True))


async def deliver(api: TelegramApi, chat_id: int, result: FetchResult) -> list[SentFile]:
    sent: list[SentFile] = []
    try:
        for step in plan_sends(result.items, result.caption):
            if step.kind == "group":
                try:
                    sent += await with_retries(lambda s=step: api.send_group(chat_id, s.items, s.caption))
                except PermanentSendError as e:
                    log.warning("Telegram refused the album (%s); sending its items one by one", e.reason[:120])
                    for n, it in enumerate(step.items):
                        sent.append(await _send_one(api, chat_id, it, step.caption if n == 0 else None, False))
            else:
                sent.append(await _send_one(api, chat_id, step.items[0], step.caption, step.as_document))
    except PermanentSendError as e:
        raise TelegramRefused(e.reason) from None
    return sent


async def deliver_cached(api: TelegramApi, chat_id: int, files: list[SentFile], caption: str) -> list[int]:
    """Re-send files already on Telegram. Returns the new message IDs (when the API reports them)."""
    ids: list[int] = []
    for step in plan_cached(files, caption):
        if step.kind == "group":
            got = await with_retries(lambda s=step: api.send_cached_group(chat_id, s.items, s.caption))
        else:
            got = await with_retries(lambda s=step: api.send_cached_one(chat_id, s.items[0], s.caption))
        got = list(got or [])
        for file, message_id in zip(step.items, got):   # where each one landed: blur, audio and share need it
            file.message_id = message_id
        ids += got
    return ids
