"""Matching /trim, /convert and /audio with a video that arrives as its own message.

- Forwarding a video with the command as the comment: Telegram sends the comment first, then the video
  without a caption. The command waits a few seconds; the video claims it.
- Sending a video, then typing the command: the video is remembered for a couple of minutes and the
  command uses it."""
from __future__ import annotations

import asyncio
import contextlib
import time
from dataclasses import dataclass, field

COMMAND_WAIT_S = 3        # a forward's video lands right behind its comment
VIDEO_WINDOW_S = 120      # time to type the command after sending a video


@dataclass
class PendingCommand:
    chat_id: int
    cmd: str
    args: str
    at: float
    taken: bool = False
    event: asyncio.Event = field(default_factory=asyncio.Event)


class Pairer:
    def __init__(self, clock=time.monotonic):
        self.clock = clock
        self._commands: dict[int, PendingCommand] = {}
        self._videos: dict[int, tuple[str, int | None, int, float]] = {}

    def offer_command(self, chat_id: int, cmd: str, args: str) -> PendingCommand:
        pending = PendingCommand(chat_id, cmd, args, self.clock())
        self._commands[chat_id] = pending
        return pending

    def claim_command(self, chat_id: int) -> PendingCommand | None:
        pending = self._commands.pop(chat_id, None)
        if pending is None or pending.taken or self.clock() - pending.at > COMMAND_WAIT_S + 2:
            return None
        pending.taken = True
        pending.event.set()
        return pending

    async def wait(self, pending: PendingCommand, timeout: float = COMMAND_WAIT_S) -> bool:
        """True if a video claimed the command (then the command handler has nothing left to do)."""
        with contextlib.suppress(asyncio.TimeoutError):
            await asyncio.wait_for(pending.event.wait(), timeout)
        if not pending.taken and self._commands.get(pending.chat_id) is pending:
            del self._commands[pending.chat_id]
        return pending.taken

    def offer_video(self, chat_id: int, file_id: str, size: int | None, message_id: int) -> None:
        self._videos[chat_id] = (file_id, size, message_id, self.clock())

    def claim_video(self, chat_id: int) -> tuple[str, int | None, int] | None:
        video = self._videos.pop(chat_id, None)
        if video is None or self.clock() - video[3] > VIDEO_WINDOW_S:
            return None
        return video[:3]
