"""🧲 Torrents through Seedr (seedr.cc): the torrent runs on Seedr's servers, Pochi only downloads the
finished file over a normal HTTPS link, so the home IP is never in the torrent swarm.

Connected once with a code typed on seedr.cc (like a TV app): no password is ever kept, only a token,
in a private file next to the cookies. Free accounts have 2 GB; Pochi deletes each torrent after sending."""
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
FATAL = ("access_denied", "expired_token", "invalid_grant", "invalid_client")   # the code can't work anymore

BASE = "https://www.seedr.cc"
RESOURCE = BASE + "/oauth_test/resource.php"
DEVICE_CODE = BASE + "/api/device/code"
DEVICE_AUTH = BASE + "/api/device/authorize"
CLIENT = "seedr_xbmc"           # Seedr's "TV app" sign-in: a code instead of a password
TOKEN = BASE + "/oauth_test/token.php"
LOGIN_CLIENT = "seedr_chrome"   # email + password sign-in (used once; only the tokens are kept)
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
    why = str(answer.get("result") or answer.get("error") or "unknown")
    return _REFUSALS.get(why, "Seedr said: " + why.replace("_", " "))


def http_json(method: str, url: str, params: dict | None = None, data: dict | None = None,
              timeout: float = 30) -> dict:
    """One call to Seedr (Python's own web client). HTTP errors come back as {"error", "status_code"}."""
    if params:
        url += "?" + urllib.parse.urlencode(params)
    body = urllib.parse.urlencode(data).encode() if data is not None else None
    req = urllib.request.Request(url, data=body, method=method, headers={"User-Agent": "Pochi"})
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


def download_file(url: str, dest: Path, counter: list, timeout: float = 60) -> None:
    """A finished file from Seedr to the Pi; counter[0] grows as bytes arrive (for the progress bar)."""
    req = urllib.request.Request(url, headers={"User-Agent": "Pochi"})
    with urllib.request.urlopen(req, timeout=timeout) as r, open(dest, "wb") as out:
        while chunk := r.read(1 << 20):
            out.write(chunk)
            counter[0] += len(chunk)


class Seedr:
    def __init__(self, token_path: Path, http=http_json, fetch=download_file):
        self.path, self.http, self.fetch = Path(token_path), http, fetch
        self._last_shape = None

    # ---- the account --------------------------------------------------------------------------------
    def connected(self) -> bool:
        return bool(self._saved().get("access_token"))

    def _saved(self) -> dict:
        try:
            data = json.loads(self.path.read_text())
            return data if isinstance(data, dict) else {}
        except (OSError, ValueError):
            return {}

    def _save(self, token: str, device_code: str | None = None, refresh: str | None = None) -> None:
        data = {"access_token": token}
        if device_code:
            data["device_code"] = device_code
        if refresh:
            data["refresh_token"] = refresh
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(data))
        os.chmod(tmp, 0o600)
        tmp.replace(self.path)

    def token(self) -> str | None:
        return self._saved().get("access_token")

    def disconnect(self) -> None:
        self.path.unlink(missing_ok=True)

    async def _http(self, *args, **kw) -> dict:
        return await asyncio.to_thread(self.http, *args, **kw)

    async def start_connect(self) -> dict:
        """A code to type on seedr.cc/devices (device_code, user_code, verification_url, expires_in, interval)."""
        answer = await self._http("GET", DEVICE_CODE, params={"client_id": CLIENT})
        if not answer.get("device_code"):
            raise SeedrError(refusal(answer))
        return answer

    async def finish_connect(self, device_code: str) -> bool:
        """True once the code was typed in (the token is saved); False while still waiting."""
        answer = await self._http("GET", DEVICE_AUTH, params={"client_id": CLIENT, "device_code": device_code})
        token = answer.get("access_token") or answer.get("token")
        if token:
            self._save(str(token), device_code)
            return True
        error = answer.get("error")
        if error in FATAL:
            raise SeedrError(refusal(answer))
        if error not in ("authorization_pending", "slow_down"):   # a new kind of answer: keep waiting
            shape = ", ".join(f"{k} (empty)" if answer[k] in (None, "", 0, [], {}) else str(k)
                              for k in sorted(answer, key=str))[:200] or "none"
            if shape != self._last_shape:   # once per kind of answer, not every few seconds
                self._last_shape = shape
                log.info("Seedr: unexpected answer while connecting (fields: %s), still waiting", shape)
        return False

    async def login(self, email: str, password: str) -> None:
        """Email + password, once: only the tokens Seedr gives back are kept, never the password."""
        answer = await self._http("POST", TOKEN, data={"grant_type": "password", "client_id": LOGIN_CLIENT,
                                                       "type": "login", "username": email, "password": password})
        if not answer.get("access_token"):
            if answer.get("error") in ("invalid_grant", "invalid_request") or answer.get("status_code") in (400, 401):
                raise SeedrError("Seedr didn't accept that email or password.")
            raise SeedrError(refusal(answer))
        self._save(str(answer["access_token"]), refresh=answer.get("refresh_token"))

    async def _renew(self, saved: dict) -> bool:
        if saved.get("refresh_token"):
            answer = await self._http("POST", TOKEN, data={"grant_type": "refresh_token",
                                                           "refresh_token": saved["refresh_token"],
                                                           "client_id": LOGIN_CLIENT})
            if answer.get("access_token"):
                self._save(str(answer["access_token"]), refresh=answer.get("refresh_token") or saved["refresh_token"])
                return True
            return False
        if saved.get("device_code"):
            return await self.finish_connect(saved["device_code"])
        return False

    # ---- calls --------------------------------------------------------------------------------------
    async def call(self, func: str, data: dict | None = None, method: str = "POST") -> dict:
        saved = self._saved()
        if not saved.get("access_token"):
            raise NotConnected("Seedr isn't connected")
        answer = await self._http(method, RESOURCE, params={"access_token": saved["access_token"], "func": func},
                                  data=data)
        if _expired(answer):   # renew once with the same sign-in, nothing to type
            if not await self._renew(saved):
                raise NotConnected("Seedr sign-in expired")
            answer = await self._http(method, RESOURCE, params={"access_token": self.token(), "func": func},
                                      data=data)
        if _expired(answer):
            raise NotConnected("Seedr sign-in expired")
        return answer

    async def add_magnet(self, magnet: str) -> dict:
        return await self.call("add_torrent", {"torrent_magnet": magnet, "folder_id": "-1"})

    async def contents(self, folder_id: int | str = 0) -> dict:
        return await self.call("list_contents", {"content_type": "folder", "content_id": str(folder_id)})

    async def file_url(self, folder_file_id: int | str) -> str:
        answer = await self.call("fetch_file", {"folder_file_id": str(folder_file_id)})
        if not answer.get("url"):
            raise SeedrError(refusal(answer))
        return answer["url"]

    async def delete(self, kind: str, item_id: int | str) -> None:
        await self.call("delete", {"delete_arr": f'[{{"type":"{kind}","id":{int(item_id)}}}]'})

    async def space(self) -> tuple[int, int]:
        answer = await self.call("get_memory_bandwidth", method="GET")
        return int(answer.get("space_used") or 0), int(answer.get("space_max") or 0)

    async def all_files(self, folder_id: int | str, depth: int = 2) -> list[dict]:
        """Every file in a finished torrent's folder (and its subfolders)."""
        listing = await self.contents(folder_id)
        files = list(listing.get("files") or [])
        if depth > 0:
            for sub in listing.get("folders") or []:
                files += await self.all_files(sub["id"], depth - 1)
        return files

    async def download(self, url: str, dest: Path, on_progress=None, total: int = 0) -> None:
        counter = [0]
        task = asyncio.create_task(asyncio.to_thread(self.fetch, url, dest, counter))
        while not task.done():
            await asyncio.wait({task}, timeout=2)
            if on_progress is not None and total:
                await on_progress(min(99.0, counter[0] * 100 / total))
        await task


def _expired(answer: dict) -> bool:
    return answer.get("error") in ("expired_token", "invalid_token") or answer.get("status_code") == 401


_LOGIN = re.compile(r"^/seedr(?:@\w+)?\s+login\s+(\S+@\S+\.\S+)\s+(.+)$", re.S)


def parse_login(text: str | None) -> tuple[str, str] | None:
    """'/seedr login me@mail.com my password' -> ('me@mail.com', 'my password')."""
    m = _LOGIN.match((text or "").strip())
    return (m.group(1), m.group(2).strip()) if m else None
