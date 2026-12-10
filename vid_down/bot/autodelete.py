"""Delete a bot message after a while (stats cards, "send me a link" nudges)."""
from __future__ import annotations

import asyncio
import logging

log = logging.getLogger(__name__)
NUDGE_TTL_S = 30
_pending: set[asyncio.Task] = set()   # keep a reference so the task isn't garbage-collected


async def _later(api, chat_id: int, message_id: int, delay: float) -> None:
    await asyncio.sleep(delay)
    try:
        await api.delete(chat_id, message_id)
    except Exception as e:   # already deleted by the person, too old, ...
        log.debug("could not delete message %s: %s", message_id, e)


def delete_later(api, chat_id: int, message_id: int, delay: float = NUDGE_TTL_S) -> asyncio.Task:
    task = asyncio.create_task(_later(api, chat_id, message_id, delay))
    _pending.add(task)
    task.add_done_callback(_pending.discard)
    return task
