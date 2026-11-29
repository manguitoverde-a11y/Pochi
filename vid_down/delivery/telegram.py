"""Delivery planning (albums of ≤10, caption on the first) and retrying sends. No aiogram here."""
from __future__ import annotations

import asyncio
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Awaitable, Callable, Literal, Protocol, TypeVar

from ..core.models import FetchResult, MediaItem

T = TypeVar("T")
ALBUM_MAX = 10
PHOTO_DOC_THRESHOLD = 10 * 1024 * 1024
GROUPABLE = ("photo", "video")


@dataclass
class SentFile:
    kind: str        # video | photo | animation | audio | document
    file_id: str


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
    async def send_text(self, chat_id: int, text: str, reply_to: int | None = None) -> int: ...
    async def edit_text(self, chat_id: int, message_id: int, text: str) -> None: ...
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


async def deliver(api: TelegramApi, chat_id: int, result: FetchResult) -> list[SentFile]:
    sent: list[SentFile] = []
    for step in plan_sends(result.items, result.caption):
        if step.kind == "group":
            sent += await with_retries(lambda s=step: api.send_group(chat_id, s.items, s.caption))
        else:
            sent.append(await with_retries(
                lambda s=step: api.send_one(chat_id, s.items[0], s.caption, as_document=s.as_document)))
    return sent


async def deliver_cached(api: TelegramApi, chat_id: int, files: list[SentFile], caption: str) -> None:
    for step in plan_cached(files, caption):
        if step.kind == "group":
            await with_retries(lambda s=step: api.send_cached_group(chat_id, s.items, s.caption))
        else:
            await with_retries(lambda s=step: api.send_cached_one(chat_id, s.items[0], s.caption))
