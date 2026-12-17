"""Plain HTTP with the stdlib, run in a thread so the event loop never blocks."""
from __future__ import annotations

import asyncio
import http.cookiejar
import json
import socket
import urllib.error
import urllib.request
from pathlib import Path
from typing import Mapping

from ..core.errors import NotFound, TimedOut, ToolFailed, TooLarge

DEFAULT_UA = "Mozilla/5.0 (X11; Linux aarch64) pochi/2"
BROWSER_HEADERS = {   # page scans: some sites only show their player to something that looks like a browser
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) "
                  "Chrome/160.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9,es;q=0.8",
}


class HttpClient:
    def _opener(self, cookie_file: Path | None = None):
        handlers = []
        if cookie_file is not None and Path(cookie_file).exists():
            jar = http.cookiejar.MozillaCookieJar(str(cookie_file))
            jar.load(ignore_discard=True, ignore_expires=True)
            handlers.append(urllib.request.HTTPCookieProcessor(jar))
        return urllib.request.build_opener(*handlers)

    def _request(self, url: str, headers: Mapping[str, str] | None):
        h = {"User-Agent": DEFAULT_UA}
        h.update(headers or {})
        return urllib.request.Request(url, headers=h)

    def _download_sync(self, url, dest: Path, timeout, headers, max_bytes) -> Path:
        dest.parent.mkdir(parents=True, exist_ok=True)
        try:
            with self._opener().open(self._request(url, headers), timeout=timeout) as resp, open(dest, "wb") as f:
                total = 0
                while chunk := resp.read(1024 * 1024):
                    total += len(chunk)
                    if total > max_bytes:
                        raise TooLarge(total)
                    f.write(chunk)
        except urllib.error.HTTPError as e:
            dest.unlink(missing_ok=True)
            if e.code in (403, 404, 410):
                raise NotFound(f"HTTP {e.code}") from None
            raise ToolFailed("http", f"HTTP {e.code}", network=e.code >= 500) from None
        except (socket.timeout, TimeoutError):
            dest.unlink(missing_ok=True)
            raise TimedOut("download") from None
        except urllib.error.URLError as e:
            dest.unlink(missing_ok=True)
            raise ToolFailed("http", str(e.reason), network=True) from None
        except TooLarge:
            dest.unlink(missing_ok=True)
            raise
        return dest

    async def download(self, url: str, dest: Path, *, timeout: float,
                       headers: Mapping[str, str] | None = None, max_bytes: int) -> Path:
        return await asyncio.to_thread(self._download_sync, url, dest, timeout, headers, max_bytes)

    def _final_url_sync(self, url, headers, cookie_file, timeout) -> str:
        try:
            with self._opener(cookie_file).open(self._request(url, headers), timeout=timeout) as resp:
                return resp.geturl()
        except urllib.error.HTTPError as e:
            if e.code in (404, 410):
                raise NotFound(f"HTTP {e.code}") from None
            raise ToolFailed("http", f"HTTP {e.code}", network=e.code >= 500) from None
        except (socket.timeout, TimeoutError):
            raise TimedOut("resolve") from None
        except urllib.error.URLError as e:
            raise ToolFailed("http", str(e.reason), network=True) from None

    async def final_url(self, url: str, *, headers: Mapping[str, str] | None = None,
                        cookie_file: Path | None = None, timeout: float = 20) -> str:
        return await asyncio.to_thread(self._final_url_sync, url, headers, cookie_file, timeout)

    def _get_json_sync(self, url, headers, timeout):
        try:
            with self._opener().open(self._request(url, headers), timeout=timeout) as resp:
                return json.loads(resp.read(5 * 1024 * 1024).decode("utf-8", errors="replace"))
        except urllib.error.HTTPError as e:
            raise ToolFailed("http", f"HTTP {e.code}") from None
        except (socket.timeout, TimeoutError):
            raise TimedOut("api") from None
        except (urllib.error.URLError, ValueError) as e:
            raise ToolFailed("http", str(e)) from None

    async def get_json(self, url: str, *, timeout: float = 10, headers: Mapping[str, str] | None = None):
        return await asyncio.to_thread(self._get_json_sync, url, headers, timeout)

    def _get_text_sync(self, url, headers, timeout, max_bytes):
        try:
            with self._opener().open(self._request(url, {**BROWSER_HEADERS, **(headers or {})}),
                                     timeout=timeout) as resp:
                raw = resp.read(max_bytes)
                charset = resp.headers.get_content_charset() or "utf-8"
        except urllib.error.HTTPError as e:
            raise ToolFailed("http", f"HTTP {e.code}") from None
        except (socket.timeout, TimeoutError):
            raise TimedOut("page") from None
        except (urllib.error.URLError, ValueError) as e:
            raise ToolFailed("http", str(e)) from None
        try:
            return raw.decode(charset, errors="replace")
        except LookupError:
            return raw.decode("utf-8", errors="replace")

    async def get_text(self, url: str, *, timeout: float = 15, headers: Mapping[str, str] | None = None,
                       max_bytes: int = 3_000_000) -> str:
        """A web page's text (the first `max_bytes` of it), as a browser would ask for it."""
        return await asyncio.to_thread(self._get_text_sync, url, headers, timeout, max_bytes)
