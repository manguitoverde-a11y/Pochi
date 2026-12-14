"""The 🧠 Boss switch for the experimental AI. Remembered across restarts. Off frees the model's RAM at once.

States: off · missing (the AI engine, Ollama, isn't installed) · downloading (first time: the model) · on."""
from __future__ import annotations

import asyncio
import contextlib
import logging

from ..text import messages as M
from .writer import ChatMemory

log = logging.getLogger(__name__)

MISSING = ("🧠 The AI engine (Ollama) isn't installed on the Pi yet. Run the installer again and answer "
           "yes to the AI step, then turn this on.")


class AiSwitch:
    def __init__(self, db, engine, lines, notify=None):
        self.db, self.engine, self.lines, self.notify = db, engine, lines, notify
        self.state = "off"
        self.memory = ChatMemory()   # the last few messages per chat, for chatting back
        self._pull: asyncio.Task | None = None

    @property
    def on(self) -> bool:
        return self.state == "on"

    async def wanted(self) -> bool:
        return await self.db.kv_get("ai") == "1"

    async def restore(self) -> None:
        """At startup: back on if the boss left it on."""
        if await self.wanted():
            await self.turn_on(announce=False)

    async def turn_on(self, announce: bool = True) -> str:
        if not await self.engine.available():
            self.state = "missing"
            await self.db.kv_set("ai", "0")
            return self.state
        await self.db.kv_set("ai", "1")
        if await self.engine.has_model():
            self._go()
        else:
            self.state = "downloading"
            self._pull = asyncio.create_task(self._download(announce), name="ai-pull")
        return self.state

    async def _download(self, announce: bool) -> None:
        log.info("Downloading the AI model (%s), first time only", getattr(self.engine, "model", "?"))
        try:
            await self.engine.pull()
        except Exception as e:
            log.warning("Couldn't download the AI model: %s", e)
            self.state = "off"
            await self.db.kv_set("ai", "0")
            if self.notify:
                await self.notify(f"🧠 Couldn't download the AI model ({e}). Try turning it on again later.")
            return
        if self.state == "downloading":
            self._go()
            if self.notify and announce:
                await self.notify("🧠 The AI is ready and on! Turn it off any time in 👑 Boss settings.")

    def _go(self) -> None:
        self.state = "on"
        self.lines.enabled = True
        M.ai = self.lines
        log.info("AI on")

    async def turn_off(self) -> None:
        await self.db.kv_set("ai", "0")
        self.state = "off"
        self.lines.enabled = False
        self.lines.clear()
        self.memory = ChatMemory()
        M.ai = None
        if self._pull is not None:
            self._pull.cancel()
        with contextlib.suppress(Exception):
            await self.engine.unload()   # its RAM comes back right away
        log.info("AI off")

    def summary(self) -> str:
        if self.state == "missing":
            return MISSING
        if self.state == "downloading":
            return "🧠 AI: downloading the model (a few minutes, first time only)"
        if self.state == "on":
            return f"🧠 AI: on · {self.lines.stats.summary()}"
        return "🧠 AI (experimental): off. Writes her lines fresh and chats back. Uses RAM only while on."
