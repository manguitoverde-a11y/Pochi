"""🌫️ Per-video spoiler blur: with the setting on 🕵️‍♀️ "per video", each download comes clear, with a 🕵️‍♀️ Blur button
for a minute. Telegram can't blur a message after it's sent, but it can swap its media for the same file
(already on Telegram, so no re-download) with the blur on. Tapping again swaps it back.

Albums get a small "🕵️‍♀️ blur this album?" note under them instead (albums can't carry buttons); one tap blurs
every photo and video in it. The offers live in memory for a couple of minutes: plenty for a 1-minute button."""
from __future__ import annotations

import asyncio
import contextlib
import secrets
import time

BUTTON = "🕵️‍♀️ Blur"
BLURRABLE = ("photo", "video", "animation")
SHOW_S = 60        # the button (or the album's note) goes away after this
KEEP_S = 180       # an offer is forgotten after this


class BlurOffers:
    def __init__(self, api, clock=time.time):
        self.api, self.clock = api, clock
        self.sleep = asyncio.sleep
        self.hiding: set[asyncio.Task] = set()
        self._offers: dict[str, dict] = {}

    def offer(self, chat_id: int, files: list, caption: str | None) -> str | None:
        """Remember what can be blurred in this delivery. None if nothing can (sounds, documents)."""
        items = [(i, f) for i, f in enumerate(files) if f.kind in BLURRABLE and f.message_id]
        if not items:
            return None
        now = self.clock()
        for tok in [t for t, o in self._offers.items() if now - o["at"] > KEEP_S]:
            del self._offers[tok]
        token = secrets.token_urlsafe(6)
        self._offers[token] = {"chat": chat_id, "at": now, "blurred": False, "single": len(files) == 1,
                               "items": [(f.message_id, f.kind, f.file_id, caption if i == 0 else None)
                                         for i, f in items]}
        return token

    def rows(self, token: str) -> list:
        return [[(BUTTON, f"blur:{token}")]]

    async def toggle(self, token: str, chat_id: int) -> bool | None:
        """Blur (or unblur) everything in that delivery. None if it's gone or someone else's."""
        o = self._offers.get(token)
        if o is None or o["chat"] != chat_id or self.clock() - o["at"] > KEEP_S:
            return None
        o["blurred"] = not o["blurred"]
        buttons = self.rows(token) if o["single"] else None   # a single message keeps its button
        for mid, kind, file_id, caption in o["items"]:
            await self.api.edit_media(chat_id, mid, kind, file_id, caption, o["blurred"], buttons=buttons)
        return o["blurred"]

    def _later(self, work) -> None:
        async def run() -> None:
            await self.sleep(SHOW_S)
            with contextlib.suppress(Exception):
                await work()
        task = asyncio.create_task(run(), name="blur-hide")
        self.hiding.add(task)
        task.add_done_callback(self.hiding.discard)

    def hide_later(self, chat_id: int, message_id: int, keep: list | None = None) -> None:
        """After a minute the 🕵️‍♀️ button goes; other buttons (📱 WhatsApp?) stay."""
        self._later(lambda: self.api.add_buttons(chat_id, message_id, keep or []))

    def delete_later(self, chat_id: int, message_id: int) -> None:
        """An album's "blur this?" note goes away after a minute."""
        self._later(lambda: self.api.delete(chat_id, message_id))
