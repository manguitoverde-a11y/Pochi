"""🧲 Torrents (boss only): a magnet goes to Seedr, Pochi watches its progress there, and once it's done the
finished files join Pochi's normal line (see sources/torrent.py). Waiting on Seedr never blocks other links.

Every step is in pochi-logs. Nothing about the torrent is kept but its name and where its status message is."""
from __future__ import annotations

import asyncio
import contextlib
import json
import logging
import time

from .seedr import NotConnected, magnet_hash, magnet_name, refusal

log = logging.getLogger(__name__)

POLL_S = 20
STALL_S = 3 * 3600      # no progress for 3 hours: give up and free the space
MISSING_POLLS = 3       # not on Seedr at all for this many checks: it was dropped
KV = "torrents"

NOT_CONNECTED = "🧲 Seedr isn't connected yet. Send /seedr to connect it (once, with a code)."


def _ascii(text: str) -> str:
    return text.encode("ascii", "replace").decode()


class Torrents:
    def __init__(self, seedr, db, api, start_job, clock=time.time, poll_s: float = POLL_S):
        self.seedr, self.db, self.api, self.start_job = seedr, db, api, start_job
        self.clock, self.poll_s = clock, poll_s
        self.pending: list[dict] = []
        self._wake = asyncio.Event()

    async def load(self) -> None:
        with contextlib.suppress(Exception):
            self.pending = json.loads(await self.db.kv_get(KV) or "[]")

    async def _save(self) -> None:
        await self.db.kv_set(KV, json.dumps(self.pending))

    async def _say(self, entry: dict, text: str) -> None:
        with contextlib.suppress(Exception):
            await self.api.edit_text(entry["chat"], entry["status"], f"🧲 {entry['name']}\n{text}")

    async def add(self, magnet: str, chat_id: int, user_id: int, message_id: int) -> None:
        if not self.seedr.connected():
            await self.api.send_text(chat_id, NOT_CONNECTED, reply_to=message_id)
            return
        try:
            answer = await self.seedr.add_magnet(magnet)
        except NotConnected:
            await self.api.send_text(chat_id, NOT_CONNECTED, reply_to=message_id)
            return
        except Exception as e:
            log.warning("Torrent: couldn't reach Seedr (%s)", _ascii(str(e))[:120])
            await self.api.send_text(chat_id, "🧲 Couldn't reach Seedr right now, try again in a bit.",
                                     reply_to=message_id)
            return
        if answer.get("result") is not True:
            log.info("Torrent: Seedr refused it (%s)", _ascii(str(answer.get("result") or answer.get("error"))))
            await self.api.send_text(chat_id, "🧲 " + refusal(answer), reply_to=message_id)
            return
        name = str(answer.get("title") or magnet_name(magnet))[:120]
        status = await self.api.send_text(chat_id, f"🧲 {name}\nAt Seedr: starting… (I'll update this)",
                                          reply_to=message_id)
        now = self.clock()
        self.pending.append({"name": name, "hash": (answer.get("torrent_hash") or magnet_hash(magnet)).lower(),
                             "chat": chat_id, "user": user_id, "message": message_id, "status": status,
                             "logged": -1, "pct": -1, "moved_at": now, "missing": 0})
        await self._save()
        log.info("Torrent: added to Seedr (%s)", _ascii(name))
        self._wake.set()

    def _find(self, items: list, entry: dict):
        for it in items or []:
            if (entry["hash"] and str(it.get("hash", "")).lower() == entry["hash"]) or it.get("name") == entry["name"]:
                return it
        return None

    async def check_once(self) -> None:
        if not self.pending:
            return
        try:
            root = await self.seedr.contents(0)
        except Exception as e:
            log.info("Torrent: couldn't check Seedr (%s), trying again soon", _ascii(str(e))[:120])
            return
        now = self.clock()
        for entry in list(self.pending):
            running = self._find(root.get("torrents"), entry)
            if running is not None:
                entry["missing"] = 0
                try:
                    pct = int(float(running.get("progress") or 0))
                except (TypeError, ValueError):
                    pct = 0
                if pct != entry["pct"]:
                    entry["pct"], entry["moved_at"] = pct, now
                step = min(100, pct) // 10 * 10
                if step > entry["logged"]:
                    entry["logged"] = step
                    log.info("Torrent: at Seedr %d%%", step)
                    await self._say(entry, f"At Seedr: {step}%")
                if now - entry["moved_at"] > STALL_S:
                    log.warning("Torrent: stuck at %d%% for 3 hours, removed from Seedr", entry["pct"])
                    with contextlib.suppress(Exception):
                        await self.seedr.delete("torrent", running["id"])
                    await self._say(entry, f"Stuck at {entry['pct']}% for 3 hours (not enough people sharing it), "
                                           "so I removed it from Seedr.")
                    self.pending.remove(entry)
                continue
            done = self._find(root.get("folders"), entry)
            if done is not None:
                log.info("Torrent: done at Seedr, joining the line to download it")
                await self._say(entry, "At Seedr: done ✅ Now downloading it here…")
                self.pending.remove(entry)
                await self.start_job(entry, done["id"])
                continue
            entry["missing"] += 1
            if entry["missing"] >= MISSING_POLLS:
                log.warning("Torrent: it's gone from Seedr")
                await self._say(entry, "Seedr dropped it (removed there, or the link was bad).")
                self.pending.remove(entry)
        await self._save()

    async def loop(self, stop: asyncio.Event) -> None:
        while not stop.is_set():
            self._wake.clear()
            await self.check_once()
            waits = [asyncio.ensure_future(stop.wait()), asyncio.ensure_future(self._wake.wait())]
            await asyncio.wait(waits, timeout=self.poll_s if self.pending else 3600,
                               return_when=asyncio.FIRST_COMPLETED)
            for w in waits:
                w.cancel()
