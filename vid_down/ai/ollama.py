"""Talking to Ollama, the small local AI engine (http://127.0.0.1:11434). Python's own web client, no extras.

The model only uses 2 of the Pi's 4 cores (downloads and squishing keep theirs), and unloads itself after a
few idle minutes so its RAM comes back."""
from __future__ import annotations

import asyncio
import json
import urllib.error
import urllib.request

MODEL = "qwen2.5:1.5b"     # about 1 GB; the boss's pick (good Spanish, quick enough on a Pi 5)
URL = "http://127.0.0.1:11434"
THREADS = 2
KEEP_ALIVE = "5m"


class Ollama:
    def __init__(self, url: str = URL, model: str = MODEL):
        self.url, self.model = url.rstrip("/"), model

    def _call(self, path: str, body: dict | None, timeout: float, method: str | None = None) -> dict:
        data = json.dumps(body).encode() if body is not None else None
        req = urllib.request.Request(self.url + path, data=data, headers={"Content-Type": "application/json"},
                                     method=method or ("POST" if body is not None else "GET"))
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read().decode() or "{}")

    async def _req(self, path: str, body: dict | None = None, timeout: float = 30, method: str | None = None) -> dict:
        return await asyncio.to_thread(self._call, path, body, timeout, method)

    async def available(self) -> bool:
        try:
            await self._req("/api/tags", timeout=5)
            return True
        except (urllib.error.URLError, OSError, ValueError):
            return False

    async def has_model(self) -> bool:
        tags = await self._req("/api/tags", timeout=5)
        names = {m.get("name", "") for m in tags.get("models", [])}
        return self.model in names or f"{self.model}:latest" in names

    async def pull(self) -> None:
        """Download the model (the first time only; a few minutes)."""
        await self._req("/api/pull", {"model": self.model, "stream": False}, timeout=3600)

    async def generate(self, prompt: str, system: str = "", max_tokens: int = 60, temperature: float = 0.9,
                       timeout: float = 60) -> str:
        body = {"model": self.model, "prompt": prompt, "system": system, "stream": False, "keep_alive": KEEP_ALIVE,
                "think": False,   # Qwen 3 / 3.5 would think out loud first: slow, and it could leak into replies
                "options": {"num_thread": THREADS, "num_predict": max_tokens, "temperature": temperature}}
        return (await self._req("/api/generate", body, timeout=timeout)).get("response", "")

    async def ram(self) -> int:
        """Bytes of RAM the model is using right now (0 = not loaded)."""
        running = await self._req("/api/ps", timeout=5)
        return sum(m.get("size", 0) for m in running.get("models", [])
                   if m.get("name") in (self.model, f"{self.model}:latest"))

    async def delete(self, name: str) -> None:
        """Remove a model from the SD card."""
        await self._req("/api/delete", {"model": name}, timeout=60, method="DELETE")

    async def unload(self) -> None:
        """Free the model's RAM right away."""
        await self._req("/api/generate", {"model": self.model, "keep_alive": 0}, timeout=30)
