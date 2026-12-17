"""🏴‍☠️ Torrents through Seedr (seedr.cc): the torrent runs on Seedr's servers, Pochi only downloads the
finished files over a normal HTTPS link, so the home IP is never in the torrent swarm.

Connected once with a personal access token made on Seedr's site (v2.seedr.cc/api/v0.1/console/tokens):
no password is ever sent or kept. The token lives in a private file next to the cookies. Free accounts
have 2 GB and one torrent at a time; Pochi deletes each torrent after sending."""
from __future__ import annotations

import asyncio
import json
import logging
import os
import re
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

from .core.models import kind_for_path

log = logging.getLogger(__name__)

API = "https://v2.seedr.cc/api/v0.1/p"
TOKENS_PAGE = "https://v2.seedr.cc/api/v0.1/console/tokens"
MAX_FILES = 10                  # a whole season at most per torrent (one album of 10)
SKIP = re.compile(r"(^|[\W_])sample([\W_]|$)", re.I)

_MAGNET = re.compile(r"magnet:\?[^\s<>\"']*?xt=urn:btih:([a-z0-9]{40}|[a-z2-7]{32})[^\s<>\"']*", re.I)


class SeedrError(Exception):
    pass


class NotConnected(SeedrError):
    pass


def find_magnets(text: str | None) -> list[str]:
    out: list[str] = []
    for m in _MAGNET.finditer(text or ""):
        if m.group(0) not in out:
            out.append(m.group(0))
    return out


def _query(magnet: str) -> dict:
    return urllib.parse.parse_qs(magnet.split("?", 1)[-1])


def magnet_name(magnet: str) -> str:
    return (_query(magnet).get("dn") or ["torrent"])[0].strip() or "torrent"


def magnet_hash(magnet: str) -> str:
    m = _MAGNET.search(magnet)
    return m.group(1).lower() if m else ""


def pick_files(files: list[dict], cap: int) -> list[dict]:
    """What to send from a finished torrent: its videos (a season in order, no 'sample' clips), else its
    music, else its biggest file. Anything over Telegram's limit is left out."""
    fits = [f for f in files if 0 < int(f.get("size") or 0) <= cap]
    by_name = lambda fs: sorted(fs, key=lambda x: x["name"].lower())   # noqa: E731
    videos = [f for f in fits if kind_for_path(Path(f["name"])) == "video" and not SKIP.search(f["name"])]
    if videos:
        return by_name(videos)[:MAX_FILES]
    music = [f for f in fits if Path(f["name"]).suffix.lower() in (".mp3", ".m4a", ".flac", ".ogg", ".opus",
                                                                   ".aac", ".wav")]
    if music:
        return by_name(music)[:MAX_FILES]
    other = [f for f in fits if Path(f["name"]).suffix.lower() not in (".txt", ".nfo", ".url", ".srt",
                                                                       ".sfv", ".md5")]
    return sorted(other, key=lambda x: -int(x["size"]))[:1]


_REFUSALS = {
    "not_enough_space_added_to_wishlist": "Not enough space on Seedr (2 GB free plan). It went to its wishlist.",
    "not_enough_space_wishlist_full": "Not enough space on Seedr (2 GB free plan).",
    "queue_full_added_to_wishlist": "Seedr's queue is full (one torrent at a time on the free plan). "
                                    "It went to its wishlist.",
}


def refusal(answer: dict) -> str:
    why = answer.get("reason_phrase") or answer.get("result") or answer.get("error_detail") or answer.get("error")
    if not why or str(why).startswith("http "):
        why = f"error {answer.get('status_code')}" if answer.get("status_code") else (why or "unknown")
    why = str(why)
    return _REFUSALS.get(why, "Seedr said: " + why.replace("_", " "))


def http_json(method: str, url: str, params: dict | None = None, data: dict | None = None,
              timeout: float = 30, headers: dict | None = None) -> dict:
    """One call to Seedr (Python's own web client). HTTP errors come back as {"error", "status_code", ...}."""
    if params:
        url += "?" + urllib.parse.urlencode(params)
    body = urllib.parse.urlencode(data).encode() if data else None
    req = urllib.request.Request(url, data=body, method=method, headers={"User-Agent": "Pochi", **(headers or {})})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            raw = r.read().decode(errors="replace")
        try:
            answer = json.loads(raw or "{}")
        except ValueError:
            return {"not_json": True}   # e.g. a web page instead of an answer
        return answer if isinstance(answer, dict) else {"not_a_dict": True}
    except urllib.error.HTTPError as e:
        try:
            answer = json.loads(e.read().decode() or "{}")
        except ValueError:
            answer = {}
        return {"error": answer.get("error", f"http {e.code}"), "status_code": e.code, **answer}


def download_file(url: str, dest: Path, counter: list, timeout: float = 60, headers: dict | None = None) -> None:
    """A finished file from Seedr to the Pi; counter[0] grows as bytes arrive (for the progress bar)."""
    req = urllib.request.Request(url, headers={"User-Agent": "Pochi", **(headers or {})})
    with urllib.request.urlopen(req, timeout=timeout) as r, open(dest, "wb") as out:
        while chunk := r.read(1 << 20):
            out.write(chunk)
            counter[0] += len(chunk)


class Seedr:
    def __init__(self, token_path: Path, http=http_json, fetch=download_file):
        self.path, self.http, self.fetch = Path(token_path), http, fetch

    # ---- the account --------------------------------------------------------------------------------
    def connected(self) -> bool:
        return bool(self.token())

    def token(self) -> str | None:
        try:
            data = json.loads(self.path.read_text())
            return data.get("access_token") if isinstance(data, dict) else None
        except (OSError, ValueError):
            return None

    def _save(self, token: str) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps({"access_token": token}))
        os.chmod(tmp, 0o600)
        tmp.replace(self.path)

    def disconnect(self) -> None:
        self.path.unlink(missing_ok=True)

    async def _request(self, method: str, path: str, token: str, data: dict | None = None) -> dict:
        return await asyncio.to_thread(self.http, method, API + path, None, data, 30,
                                       {"Authorization": f"Bearer {token}"})

    async def connect(self, token: str) -> None:
        """Check a personal access token works, then keep it (privately)."""
        answer = await self._request("GET", "/user", token)
        if _expired(answer) or answer.get("status_code"):
            raise SeedrError("Seedr didn't accept that token. Make a new one and send it again.")
        self._save(token)

    # ---- calls --------------------------------------------------------------------------------------
    async def call(self, method: str, path: str, data: dict | None = None) -> dict:
        token = self.token()
        if not token:
            raise NotConnected("Seedr isn't connected")
        answer = await self._request(method, path, token, data)
        if _expired(answer):
            raise NotConnected("Seedr no longer accepts the token")
        return answer

    async def add_magnet(self, magnet: str) -> dict:
        return await self.call("POST", "/tasks", {"magnet": magnet})

    async def tasks(self) -> list[dict]:
        answer = await self.call("GET", "/tasks")
        return list(answer.get("tasks") or [])

    async def root_folders(self) -> list[dict]:
        answer = await self.call("GET", "/fs/root/contents")
        return [{**f, "name": f.get("name") or Path(str(f.get("path", ""))).name} for f in answer.get("folders") or []]

    async def folder_name(self, folder_id: int | str) -> str:
        answer = await self.call("GET", f"/fs/folder/{int(folder_id)}")
        info = answer.get("folder") if isinstance(answer.get("folder"), dict) else answer
        return Path(str(info.get("name") or info.get("path") or "")).name

    async def file_url(self, file_id: int | str) -> str:
        answer = await self.call("GET", f"/download/file/{int(file_id)}/url")
        if not answer.get("url"):
            raise SeedrError(refusal(answer))
        return answer["url"]

    async def delete(self, kind: str, item_id: int | str) -> None:
        path = f"/tasks/{int(item_id)}" if kind == "torrent" else f"/fs/{kind}/{int(item_id)}"
        await self.call("DELETE", path)

    async def space(self) -> tuple[int, int]:
        storage = ((await self.call("GET", "/user")).get("account") or {}).get("storage") or {}
        return int(storage.get("used") or 0), int(storage.get("limit") or 0)

    async def all_files(self, folder_id: int | str, depth: int = 2, prefix: str = "") -> list[dict]:
        """Every file in a finished torrent's folder (and its subfolders), as {folder_file_id, name, size}."""
        listing = await self.call("GET", f"/fs/folder/{int(folder_id)}/contents")
        files = [{"folder_file_id": int(f["id"]), "name": prefix + str(f.get("name", "")),
                  "size": int(f.get("size") or 0)} for f in listing.get("files") or []]
        if depth > 0:
            for sub in listing.get("folders") or []:
                name = Path(str(sub.get("name") or sub.get("path") or "")).name
                files += await self.all_files(sub["id"], depth - 1, f"{prefix}{name}/" if name else prefix)
        return files

    async def download(self, url: str, dest: Path, on_progress=None, total: int = 0) -> None:
        counter = [0]
        host = (urllib.parse.urlsplit(url).hostname or "").lower()
        own = host == "seedr.cc" or host.endswith(".seedr.cc")   # the token only ever goes to Seedr itself
        auth = {"Authorization": f"Bearer {self.token()}"} if own else None
        task = asyncio.create_task(asyncio.to_thread(self.fetch, url, dest, counter, 60, auth))
        while not task.done():
            await asyncio.wait({task}, timeout=2)
            if on_progress is not None and total:
                await on_progress(min(99.0, counter[0] * 100 / total))
        await task


def _expired(answer: dict) -> bool:
    return answer.get("error") in ("expired_token", "invalid_token") or answer.get("status_code") in (401, 403)


_TOKEN = re.compile(r"^/seedr(?:@\w+)?\s+token\s+(\S+)\s*$")


def parse_token(text: str | None) -> str | None:
    """'/seedr token abc123' -> 'abc123'."""
    m = _TOKEN.match((text or "").strip())
    return m.group(1) if m else None
