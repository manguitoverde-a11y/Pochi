"""Share delivered downloads to the admin's Telegram channel with one tap.

The bot is linked to a channel when the admin adds it there as an administrator. After a delivery the
person gets a "Share to <channel>" button; tapping it re-posts the same Telegram files (no re-download).
Only Telegram file IDs and the caption are kept for this, never links, and offers expire after a week."""
from __future__ import annotations

import asyncio
import contextlib
import json
import logging
import secrets
import time
from dataclasses import asdict

from ..delivery.telegram import SentFile, deliver_cached
from ..text import messages as M

log = logging.getLogger(__name__)
OFFER_TTL_S = 7 * 24 * 3600
HIDE_AFTER_S = 30   # the Share button (or an album's "Share this?" message) goes away after this


class Sharing:
    def __init__(self, db, api, admin_id: int, clock=time.time):
        self.db, self.api, self.admin_id, self.clock = db, api, admin_id, clock
        self.sleep = asyncio.sleep
        self.hiding: set[asyncio.Task] = set()

    def _later(self, work) -> None:
        async def run() -> None:
            await self.sleep(HIDE_AFTER_S)
            with contextlib.suppress(Exception):
                await work()
        task = asyncio.create_task(run(), name="share-hide")
        self.hiding.add(task)
        task.add_done_callback(self.hiding.discard)

    async def channel(self) -> tuple[int, str] | None:
        raw = await self.db.kv_get("share_channel")
        if not raw:
            return None
        d = json.loads(raw)
        return d["id"], d["title"]

    async def link(self, chat_id: int, title: str, by: int) -> str | None:
        if by != self.admin_id:
            return None
        await self.db.kv_set("share_channel", json.dumps({"id": chat_id, "title": title}))
        log.info("Share channel linked: %s", chat_id)
        return (f"✅ Linked channel \"{title}\". Downloads now get a Share button. "
                f"Use /channel to choose who can share.")

    async def unlink(self) -> None:
        await self.db.kv_set("share_channel", None)

    async def everyone(self) -> bool:
        return await self.db.kv_get("share_everyone") == "1"

    async def set_everyone(self, value: bool) -> None:
        await self.db.kv_set("share_everyone", "1" if value else "0")

    async def can_share(self, user_id: int) -> bool:
        return user_id == self.admin_id or await self.everyone()

    async def offer(self, user_id: int, chat_id: int, files: list[SentFile], caption: str,
                    message_ids: list[int], extra_rows: list | None = None) -> bool:
        """Adds the Share button (and extra_rows under it). False = nothing was added."""
        ch = await self.channel()
        if ch is None or not files or not await self.can_share(user_id):
            return False
        token = secrets.token_urlsafe(9)
        await self.db.share_put(token, user_id, [{"kind": f.kind, "file_id": f.file_id} for f in files],
                                caption, self.clock())
        rows = [[(M.SHARE_BUTTON.format(channel=ch[1]), f"share:{token}")]]
        if len(message_ids) == 1:
            mid = message_ids[0]
            await self.api.add_buttons(chat_id, mid, rows + (extra_rows or []))
            self._later(lambda: self.api.add_buttons(chat_id, mid, extra_rows or []))   # other buttons stay
        else:   # albums can't carry buttons in Telegram: a small message below it does
            note = await self.api.send_text(chat_id, M.SHARE_PROMPT.format(channel=ch[1]), buttons=rows)
            self._later(lambda: self.api.delete(chat_id, note))
            return False
        return True

    async def share(self, token: str, user_id: int) -> tuple[str, bool]:
        ch = await self.channel()
        if ch is None:
            return M.SHARE_NO_CHANNEL, False
        if not await self.can_share(user_id):
            return M.SHARE_NOT_ALLOWED, False
        offer = await self.db.share_get(token)
        if offer is None or self.clock() - offer["created_at"] > OFFER_TTL_S:
            return M.SHARE_EXPIRED, False
        if offer["shared"]:
            return M.SHARE_ALREADY, False
        await deliver_cached(self.api, ch[0], [SentFile(**f) for f in offer["files"]], offer["caption"])
        await self.db.share_mark(token)
        log.info("Shared a download to the channel")
        return M.SHARED.format(channel=ch[1]), True


__all__ = ["Sharing", "asdict"]
