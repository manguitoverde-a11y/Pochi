"""⏹ Stop and send / /livestop: who is recording what, so a recording can be ended early."""
from __future__ import annotations

import asyncio


class LiveStops:
    def __init__(self):
        self._live: dict[str, tuple[int, asyncio.Event]] = {}   # job id -> (who started it, stop signal)

    def start(self, job_id: str, user_id: int) -> asyncio.Event:
        event = asyncio.Event()
        self._live[job_id] = (user_id, event)
        return event

    def done(self, job_id: str) -> None:
        self._live.pop(job_id, None)

    def stop(self, job_id: str, by: int, boss: bool) -> bool:
        """The ⏹ button: only the person who started it, or the boss."""
        entry = self._live.get(job_id)
        if entry is None or (entry[0] != by and not boss):
            return False
        entry[1].set()
        return True

    def stop_for(self, user_id: int, boss: bool) -> bool:
        """/livestop: their own recording; the boss with none of their own stops the one running."""
        mine = [job for job, (uid, _) in self._live.items() if uid == user_id]
        targets = mine or (list(self._live) if boss else [])
        for job in targets:
            self._live[job][1].set()
        return bool(targets)
