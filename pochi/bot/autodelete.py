"""Tidying up: commands, their replies, nudges and update notices disappear after a while
(settings.cleanup_after_s). Downloads, milestones, the Sunday report, warnings and a failed link's note
(🧱 the link tucked inside, bot/status.py) stay.

The list of messages to delete lives in the database, so a restart or /update doesn't leave any behind.
While a handler runs, `tidying` collects the text messages Pochi sends back to that chat (the request
middleware calls note_sent); `finish` schedules them, plus the person's own message, when the handler was
a command or asked to be tidied, unless it queued a download (keep())."""
from __future__ import annotations

import asyncio
import contextlib
import logging
import time
from contextvars import ContextVar
from dataclasses import dataclass, field

log = logging.getLogger(__name__)


class Cleaner:
    def __init__(self, db, api, after_s: float, clock=time.time):
        self.db, self.api, self.after_s, self.clock = db, api, after_s, clock
        self.buttons = None   # bot.buttons.Buttons, swept along with the deletions

    async def later(self, chat_id: int, *message_ids: int, after: float | None = None) -> None:
        ids = [m for m in message_ids if m]
        if ids:
            await self.db.cleanup_add(chat_id, ids, self.clock() + (after or self.after_s))

    async def bump(self, chat_id: int, message_id: int) -> None:
        """Someone tapped a button on it: give them the full time again."""
        await self.db.cleanup_bump(chat_id, message_id, self.clock() + self.after_s)

    async def sweep(self) -> None:
        if self.buttons is not None:   # 🔘 brief buttons whose time is up (bot/buttons.py)
            try:
                await self.buttons.sweep()
            except Exception:
                log.exception("button sweep failed")
        for chat_id, message_id in await self.db.cleanup_due(self.clock()):
            try:
                await self.api.delete(chat_id, message_id)
            except Exception as e:   # already deleted by the person, too old, ...
                log.debug("could not delete message %s: %s", message_id, e)
            await self.db.cleanup_remove(chat_id, message_id)

    async def loop(self, stop: asyncio.Event, every: float = 5) -> None:
        while not stop.is_set():
            try:
                await self.sweep()
            except Exception:
                log.exception("cleanup sweep failed")
            with contextlib.suppress(asyncio.TimeoutError):
                await asyncio.wait_for(stop.wait(), every)


@dataclass
class Tidy:
    chat_id: int
    user_message_id: int | None
    tidy: bool
    keep: bool = False
    after: float | None = None   # a different time than usual
    sent: list[int] = field(default_factory=list)


_current: ContextVar[Tidy | None] = ContextVar("tidy", default=None)


@contextlib.contextmanager
def tidying(chat_id: int, user_message_id: int | None, tidy: bool):
    t = Tidy(chat_id, user_message_id, tidy)
    token = _current.set(t)
    try:
        yield t
    finally:
        _current.reset(token)


def keep() -> None:
    """A download was queued: its status message and the link stay (they're tidied when it's done or fails)."""
    t = _current.get()
    if t is not None:
        t.keep = True


def tidy(after: float | None = None) -> None:
    """Tidy this one even though it isn't a command (a 'send me a link' nudge, a file the boss sent)."""
    t = _current.get()
    if t is not None:
        t.tidy = True
        if after:
            t.after = after


def note_sent(method: str, chat_id: int | None, message_id: int | None) -> None:
    """Called for every message Pochi sends; only text replies to this chat during a handler count."""
    t = _current.get()
    if t is not None and method == "SendMessage" and chat_id == t.chat_id and message_id:
        t.sent.append(message_id)


async def finish(cleaner: Cleaner | None, t: Tidy) -> None:
    if cleaner is None or t.keep or not t.tidy:
        return
    try:
        await cleaner.later(t.chat_id, *([t.user_message_id] if t.user_message_id else []), *t.sent, after=t.after)
    except Exception:
        log.exception("could not schedule cleanup")
