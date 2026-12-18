"""💬 Find subtitles: a button under torrent movies and episodes. Tapping it looks the video up on
OpenSubtitles in the person's language (/settings → 💬 Subtitles) and burns the subtitles in."""
from __future__ import annotations

import contextlib
import json
import logging
import secrets
import time

from .bot.autodelete import keep
from .opensubs import LANG_NAMES, SubsError

NOT_YOURS = "That video is not yours."   # the only replies that leave the button there
ALREADY = "💬 Already on it."   # a second tap on the same button (one search per button)
NOT_CONNECTED = "OpenSubtitles isn't connected yet. Boss: send /opensubs to connect it."

log = logging.getLogger(__name__)

KV = "find_subs"
KEEP = 300              # buttons remembered (the oldest go first)
NOTE_HOURS = 6          # an album's "Find subtitles for:" note stays this long


class FindSubs:
    def __init__(self, db, api, opensubs, queue_burn, cleaner=None, clock=time.time, boss_id=None):
        self.db, self.api, self.subs, self.queue_burn = db, api, opensubs, queue_burn
        self.cleaner, self.clock, self.boss_id = cleaner, clock, boss_id
        self.claimed: set[str] = set()   # buttons already tapped (a double tap searches once)

    async def _all(self) -> dict:
        with contextlib.suppress(Exception):
            data = json.loads(await self.db.kv_get(KV) or "{}")
            return data if isinstance(data, dict) else {}
        return {}

    async def _remember(self, entries: list[dict]) -> list[str]:
        data = await self._all()
        toks = []
        for e in entries:
            tok = secrets.token_hex(4)
            data[tok] = {**e, "at": self.clock()}
            toks.append(tok)
        if len(data) > KEEP:
            for old in sorted(data, key=lambda k: data[k].get("at", 0))[:len(data) - KEEP]:
                data.pop(old)
        await self.db.kv_set(KV, json.dumps(data))
        return toks

    async def offer(self, job, files, caption: str = "") -> list:
        """Buttons for a single video (returned), or one note for an album (sent here)."""
        info = (job.payload or {}).get("find_subs")
        if info is None:   # not a torrent
            return []
        if not any(info):
            log.info("Find subtitles: no button, subtitles already came with it")
            return []
        if self.subs is None or not self.subs.connected():
            log.info("Find subtitles: no button, OpenSubtitles not connected (/opensubs)")
            if job.user_id != self.boss_id:
                return []   # the boss still sees it: tapping says how to connect
        videos = [f for f in files if f.kind == "video"]
        pairs = [(f, i) for f, i in zip(videos, info) if i and f.message_id]
        if not pairs:
            return []
        toks = await self._remember([{"hash": i.get("hash"), "name": i["name"], "file_id": f.file_id,
                                      "message": f.message_id, "chat": job.chat_id, "user": job.user_id,
                                      "caption": caption if len(videos) == 1 else ""}
                                     for f, i in pairs])
        if len(videos) == 1:
            return [[("💬 Find subtitles", f"fs:{toks[0]}")]]
        rows = [[(f"💬 {i['name'][:40]}", f"fs:{t}")] for (_, i), t in zip(pairs, toks)]
        mid = await self.api.send_text(job.chat_id, "💬 Find subtitles for:", buttons=rows)
        if self.cleaner is not None and mid:
            await self.cleaner.later(job.chat_id, mid, after=NOTE_HOURS * 3600)
        return []

    async def check(self, data: str, user_id: int) -> str | None:
        """Quick: why this tap can't go ahead (None = it can)."""
        entry = (await self._all()).get((data or "").partition(":")[2])
        if entry is None:
            return "That button is too old, sorry."
        if entry["user"] != user_id:
            return NOT_YOURS
        if entry.get("used") or (data or "").partition(":")[2] in self.claimed:
            return ALREADY
        if self.subs is None or not self.subs.connected():
            return NOT_CONNECTED
        return None

    async def tap(self, data: str, user_id: int, lang: str) -> str:
        problem = await self.check(data, user_id)
        if problem:
            return problem
        tok = (data or "").partition(":")[2]
        if tok in self.claimed:   # no await since check(): two fast taps can't both get past here
            return ALREADY
        self.claimed.add(tok)
        entries = await self._all()
        entry = entries[tok]
        entry["used"] = True   # remembered, so it stays one search even after a restart
        await self.db.kv_set(KV, json.dumps(entries))
        name = LANG_NAMES.get(lang, lang)
        chat, video = entry["chat"], entry["message"]
        status = await self.api.send_text(chat, f"💬 Looking for {name} subtitles…", reply_to=video)
        try:
            best = await self.subs.search(entry.get("hash"), entry["name"], lang)
            if best is None:
                log.info("Subtitles: no %s ones found", name)
                await self._end(chat, status, f"💬 No {name} subtitles found for this one. "
                                              "If you have the file, send it with /subs.")
                return f"No {name} subtitles found"
            text, left = await self.subs.download(best["file_id"])
        except SubsError as e:
            log.info("Subtitles: %s", str(e).encode("ascii", "replace").decode())
            await self._end(chat, status, f"💬 {e}")
            return "Couldn't get subtitles"
        log.info("Subtitles: found %s ones%s, %s left today", name, " (exact match)" if best["exact"] else "",
                 left if left is not None else "?")
        keep()   # sent from a button tap: without this, the status would vanish mid-burn
        await self.queue_burn(chat_id=chat, user_id=user_id, video_message_id=video, file_id=entry["file_id"],
                              subs_text=text, status_message_id=status, video_name=entry["name"], lang=lang,
                              caption=entry.get("caption", ""))
        exact = " (made for this exact video)" if best["exact"] else ""
        today = f" · {left} left today" if left is not None else ""
        await self.api.edit_text(chat, status, f"💬 Found {name} subtitles{exact}{today}! Getting them ready…")
        return f"Found {name} subtitles!"

    async def _end(self, chat: int, status: int, text: str) -> None:
        await self.api.edit_text(chat, status, text)
        if self.cleaner is not None:
            await self.cleaner.later(chat, status)
