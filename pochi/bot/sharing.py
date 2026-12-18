"""Share delivered downloads to the admin's Telegram channel with one tap.

The bot is linked to a channel when the admin adds it there as an administrator. After a delivery the
person gets a "Share to <channel>" button; tapping it re-posts the same Telegram files (no re-download).
Only Telegram file IDs and the caption are kept for this, never links, and offers expire after a week."""
from __future__ import annotations

import json
import logging
import secrets
import time
from dataclasses import asdict

from ..delivery.telegram import SentFile, deliver_cached
from ..text import messages as M

log = logging.getLogger(__name__)
OFFER_TTL_S = 7 * 24 * 3600
SHOW_S = 30   # the Share button (or an album's "Share this?" message) goes away after this


class Sharing:
    def __init__(self, db, api, admin_id: int, clock=time.time, cleaner=None):
        self.db, self.api, self.admin_id, self.clock, self.cleaner = db, api, admin_id, clock, cleaner
        self.posting: set[str] = set()   # a double tap on 📢 posts once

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
                    message_ids: list[int]) -> list:
        """The Share row for a single message (the caller shows it, brief, via bot/buttons.py).
        An album gets a small "Share this?" message instead (albums can't carry buttons); [] then."""
        ch = await self.channel()
        if ch is None or not files or not await self.can_share(user_id):
            return []
        token = secrets.token_urlsafe(9)
        await self.db.share_put(token, user_id, [{"kind": f.kind, "file_id": f.file_id} for f in files],
                                caption, self.clock())
        rows = [[(M.SHARE_BUTTON.format(channel=ch[1]), f"share:{token}")]]
        if len(message_ids) == 1:
            return rows
        note = await self.api.send_text(chat_id, M.SHARE_PROMPT.format(channel=ch[1]), buttons=rows)
        if self.cleaner is not None and note:
            await self.cleaner.later(chat_id, note, after=SHOW_S)
        return []

    async def share(self, token: str, user_id: int) -> tuple[str, bool]:
        ch = await self.channel()
        if ch is None:
            return M.SHARE_NO_CHANNEL, False
        if not await self.can_share(user_id):
            return M.SHARE_NOT_ALLOWED, False
        offer = await self.db.share_get(token)
        if offer is None or self.clock() - offer["created_at"] > OFFER_TTL_S:
            return M.SHARE_EXPIRED, False
        if offer["shared"] or token in self.posting:
            return M.SHARE_ALREADY, False
        self.posting.add(token)   # no await since the check: a second fast tap stops above
        try:
            await deliver_cached(self.api, ch[0], [SentFile(**f) for f in offer["files"]], offer["caption"])
            await self.db.share_mark(token)
        finally:
            self.posting.discard(token)
        log.info("Shared a download to the channel")
        return M.SHARED.format(channel=ch[1]), True


__all__ = ["Sharing", "asdict"]
