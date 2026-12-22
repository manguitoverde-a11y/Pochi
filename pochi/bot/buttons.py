"""🔘 The one rule for buttons under a message Pochi sent.

Short buttons share a line (pack). Every feature hands its rows to `Buttons.put` as a group that either stays (`stay`: 📱 WhatsApp?, 💬 Find
subtitles) or goes after a while (`brief`: 📢 Share, 🎧 Just the audio, 🕵️‍♀️ Blur). All groups show at once,
in the order given. The "goes after" times live in the database and the cleaner's sweep acts on them, so
a restart or /update never leaves a button behind.

New feature with a button? Return its rows and add them here as stay(...) or brief(...). Never set a
message's buttons directly: tests/bot/test_buttons.py fails if anything else does."""
from __future__ import annotations

import asyncio
import json
import logging
import time

log = logging.getLogger(__name__)
KV = "buttons"
BRIEF_S = 60        # the usual "goes after a minute"
FORGET_S = 3600     # how long a message is remembered once only staying buttons are left


def stay(rows: list | None) -> dict:
    return {"rows": rows or [], "for": None}


def brief(rows: list | None, seconds: float = BRIEF_S) -> dict:
    return {"rows": rows or [], "for": seconds}


def _rows(raw) -> list:
    return [[tuple(b) for b in row] for row in raw]


LINE = 30   # letters that fit on one line of buttons on a phone, about


def pack(rows: list) -> list:
    """Short one-button rows share a line (up to 3, if their labels fit); a long label or a row that already
    holds several buttons keeps its own line."""
    out, line = [], []
    for row in rows:
        if len(row) != 1 or len(row[0][0]) > LINE // 2 + 4:
            if line:
                out.append(line)
                line = []
            out.append(list(row))
            continue
        if line and (len(line) == 3 or sum(len(b[0]) for b in line) + len(row[0][0]) > LINE):
            out.append(line)
            line = []
        line.append(row[0])
    if line:
        out.append(line)
    return out


class Buttons:
    def __init__(self, db, api, clock=time.time):
        self.db, self.api, self.clock = db, api, clock
        self.lock = asyncio.Lock()

    async def _load(self) -> dict:
        return json.loads(await self.db.kv_get(KV) or "{}")

    async def _save(self, boards: dict) -> None:
        await self.db.kv_set(KV, json.dumps(boards) if boards else None)

    @staticmethod
    def _showing(groups: list, now: float) -> list:
        return pack([row for g in groups if g["until"] is None or g["until"] > now for row in _rows(g["rows"])])

    async def put(self, chat_id: int, message_id: int, *groups: dict) -> None:
        """Show these groups under the message now; brief ones are removed later on their own."""
        now = self.clock()
        board = [{"rows": g["rows"], "until": None if g["for"] is None else now + g["for"]}
                 for g in groups if g["rows"]]
        if not board:
            return
        await self.api.add_buttons(chat_id, message_id, self._showing(board, now))
        async with self.lock:
            boards = await self._load()
            key = f"{chat_id}:{message_id}"
            if any(g["until"] is not None for g in board):
                boards[key] = board
            else:
                boards.pop(key, None)
            await self._save(boards)

    async def current(self, chat_id: int, message_id: int) -> list | None:
        """The rows showing right now (None = not one of ours, or long gone)."""
        board = (await self._load()).get(f"{chat_id}:{message_id}")
        return None if board is None else self._showing(board, self.clock())

    async def tapped(self, message, data: str) -> None:
        """📱 / 💬 / 🎧 are used once: take the tapped button off, keep the rest (and keep it gone for good)."""
        if message is None:
            return
        chat_id, mid = message.chat.id, message.message_id
        markup = getattr(message, "reply_markup", None)
        showing = [[(b.text, b.callback_data) for b in row] for row in getattr(markup, "inline_keyboard", None) or []]
        left = [r for r in ([b for b in row if b[1] != data] for row in showing) if r]
        async with self.lock:
            boards = await self._load()
            board = boards.get(f"{chat_id}:{mid}")
            if board is not None:
                for g in board:
                    g["rows"] = [r for r in ([b for b in row if b[1] != data] for row in g["rows"]) if r]
                await self._save(boards)
        if left != showing:
            await self.api.add_buttons(chat_id, mid, left)

    async def sweep(self) -> None:
        """Take off whatever's time is up (the cleaner calls this every few seconds)."""
        now, edits = self.clock(), []
        async with self.lock:
            boards = await self._load()
            if not boards:
                return
            for key, board in list(boards.items()):
                due = [g for g in board if g["until"] is not None and g["until"] <= now and not g.get("done")]
                if due:
                    for g in due:
                        g["done"] = True
                    edits.append((key, self._showing(board, now)))
                last = max((g["until"] or 0) for g in board)
                if all(g["until"] is None or g.get("done") for g in board) and now - last > FORGET_S:
                    del boards[key]
            await self._save(boards)
        for key, rows in edits:
            chat, _, mid = key.partition(":")
            try:
                await self.api.add_buttons(int(chat), int(mid), rows)
            except Exception as e:
                log.info("could not update the buttons on message %s: %s", mid, e)
