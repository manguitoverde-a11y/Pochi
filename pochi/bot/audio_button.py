"""🎧 "Just the audio" under downloaded videos (for a minute): one tap and the MP3 of that same video
arrives, with its caption (an /audio job on the file already in the chat, so the link isn't needed or kept)."""
from __future__ import annotations

import contextlib
import json
import secrets
import time

from ..core.models import Job, new_job_id
from .autodelete import keep
from .status import queued_text

ALREADY = "🎧 Already on it."   # a second tap on the same button (one MP3 per button)
NOT_YOURS = "That video is not yours."   # the only replies that leave the button there

KV = "audio_buttons"
KEEP = 300


class AudioButton:
    def __init__(self, db, api, queue, clock=time.time):
        self.db, self.api, self.queue, self.clock = db, api, queue, clock
        self.claimed: set[str] = set()   # buttons already tapped (a double tap makes one MP3)

    async def _all(self) -> dict:
        with contextlib.suppress(Exception):
            data = json.loads(await self.db.kv_get(KV) or "{}")
            return data if isinstance(data, dict) else {}
        return {}

    async def offer(self, job, files, caption: str | None = None) -> list:
        videos = [f for f in files if f.kind == "video"]
        if getattr(job, "kind", "link") != "link" or len(files) != 1 or len(videos) != 1 or not videos[0].message_id:
            return []
        data = await self._all()
        tok = secrets.token_hex(4)
        data[tok] = {"file_id": videos[0].file_id, "chat": job.chat_id, "user": job.user_id,
                     "message": videos[0].message_id, "caption": caption or "", "at": self.clock()}
        if len(data) > KEEP:
            for old in sorted(data, key=lambda k: data[k].get("at", 0))[:len(data) - KEEP]:
                data.pop(old)
        await self.db.kv_set(KV, json.dumps(data))
        return [[("🎧 Just the audio", f"au:{tok}")]]

    async def tap(self, data: str, user_id: int) -> str:
        tok = (data or "").partition(":")[2]
        entries = await self._all()
        entry = entries.get(tok)
        if entry is None:
            return "That button is too old, sorry."
        if entry["user"] != user_id:
            return NOT_YOURS
        if entry.get("used") or tok in self.claimed:
            return ALREADY
        self.claimed.add(tok)   # no await since the check: two fast taps can't both get here
        entry["used"] = True
        await self.db.kv_set(KV, json.dumps(entries))
        job = Job(id=new_job_id(), user_id=user_id, chat_id=entry["chat"], message_id=entry["message"],
                  kind="audio", payload={"file_id": entry["file_id"], "keep_message": True,
                                         "caption": entry.get("caption", "")}, site="local")
        queued, running = await self.queue.counts()
        keep()   # sent from a button tap: the status stays until the MP3 arrives
        job.status_message_id = await self.api.send_text(entry["chat"], queued_text(queued + running + 1, None),
                                                         reply_to=entry["message"])
        await self.queue.enqueue(job)
        return "🎧 Getting the audio…"
