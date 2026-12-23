"""Talking to Ollama, the small local AI engine (http://127.0.0.1:11434). Python's own web client, no extras.

The model only uses 2 of the Pi's 4 cores (downloads and squishing keep theirs), and unloads itself after a
few idle minutes so its RAM comes back."""
from __future__ import annotations

import asyncio
import json
import logging
import urllib.error
import urllib.request

from .ram import CONTEXT   # a small context window: much less RAM per model

log = logging.getLogger(__name__)

MODEL = "hf.co/SicariusSicariiStuff/Fiendish_LLAMA_3B_GGUF:Q4_K_M"   # 2.2 GB; see ai/switch.py DEFAULT_MODEL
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
        names = {m.get("name", "").lower() for m in tags.get("models", [])}
        return self.model.lower() in names or f"{self.model}:latest".lower() in names

    async def models(self) -> dict[str, int]:
        """🧪 Every model on the Pi and its size in bytes."""
        tags = await self._req("/api/tags", timeout=5)
        return {m.get("name", ""): int(m.get("size") or 0) for m in tags.get("models", [])}

    async def pull(self, on_progress=None) -> None:
        """Download the model (the first time only; a few minutes), its progress in pochi-logs."""
        progress = on_progress or PullLog(self.model).feed
        await asyncio.to_thread(self._stream, "/api/pull", {"model": self.model, "stream": True}, 3600, progress)

    def _stream(self, path: str, body: dict, timeout: float, on_line) -> None:
        req = urllib.request.Request(self.url + path, data=json.dumps(body).encode(),
                                     headers={"Content-Type": "application/json"}, method="POST")
        with urllib.request.urlopen(req, timeout=timeout) as r:
            for raw in r:
                line = raw.decode(errors="replace").strip()
                if line:
                    on_line(line)
                    err = _json(line).get("error")
                    if err:
                        raise OSError(err)

    async def generate(self, prompt: str, system: str = "", max_tokens: int = 60, temperature: float = 0.9,
                       timeout: float = 60, fmt: dict | None = None) -> str:
        """fmt: a JSON schema the answer must follow (the ⚖️ judge's three yes/no boxes)."""
        body = {"model": self.model, "prompt": prompt, "system": system, "stream": False, "keep_alive": KEEP_ALIVE,
                "think": False,   # Qwen 3 / 3.5 would think out loud first: slow, and it could leak into replies
                "options": {"num_thread": THREADS, "num_predict": max_tokens, "temperature": temperature,
                            "num_ctx": CONTEXT, "repeat_penalty": 1.2,
                            "stop": ["\u200c\u200c\u200c"]}}   # stuck repeating an invisible character: stop
        if fmt is not None:
            body["format"] = fmt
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


def _json(line: str) -> dict:
    try:
        data = json.loads(line)
        return data if isinstance(data, dict) else {}
    except ValueError:
        return {}


class PullLog:
    """Ollama's download updates as pochi-logs lines: each step once, and the big part every 10%."""
    BIG = 50_000_000   # parts smaller than this (settings, license...) aren't worth a percentage

    def __init__(self, model: str):
        self.model, self.said, self.step = model, None, -1

    def _log(self, text: str) -> None:
        log.info("AI model %s: %s", self.model, text)

    def feed(self, line: str) -> None:
        data = _json(line)
        status, total, done = data.get("status", ""), data.get("total") or 0, data.get("completed") or 0
        if data.get("digest"):
            if total < self.BIG:
                return
            step = min(100, done * 100 // total) // 10 * 10
            if step > self.step:
                self.step = step
                self._log(f"downloading {step}% ({done / 1e9:.1f} of {total / 1e9:.1f} GB)")
            return
        if status and status != self.said:
            self.said = status
            self._log("downloaded" if status == "success" else status)
