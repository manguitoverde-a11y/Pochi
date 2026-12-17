"""💬 Subtitles from OpenSubtitles.com for torrent movies and episodes, in each person's language (EN/ES/PT).

Found by the video's fingerprint first (OpenSubtitles' own hash: it matches the exact release, so the
timing fits), then by its name. Needs a free API key (opensubtitles.com/en/consumers): 5 downloads a day;
signing in with a free account raises it to 20. The key (and the sign-in, if given) live in a private
file next to the cookies."""
from __future__ import annotations

import asyncio
import json
import os
import struct
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

API = "https://api.opensubtitles.com/api/v1"
CONSUMERS_PAGE = "https://www.opensubtitles.com/en/consumers"
AGENT = "Pochi v1"
LANGS = ("en", "es", "pt")
API_LANG = {"en": "en", "es": "es", "pt": "pt-br,pt-pt"}
LANG_NAMES = {"en": "English", "es": "Spanish", "pt": "Portuguese"}
FLAGS = {"en": "🇺🇸", "es": "🇪🇸", "pt": "🇧🇷"}
TOKEN_S = 23 * 3600          # a sign-in lasts about a day: renewed a bit before
CHUNK = 65536


class SubsError(Exception):
    pass


def movie_hash(path: Path) -> str | None:
    """OpenSubtitles' fingerprint: the size plus the 64-bit sums of the first and last 64 KB."""
    size = path.stat().st_size
    if size < CHUNK * 2:
        return None
    total = size
    with open(path, "rb") as f:
        for offset in (0, size - CHUNK):
            f.seek(offset)
            for (value,) in struct.iter_unpack("<Q", f.read(CHUNK)):
                total = (total + value) & 0xFFFFFFFFFFFFFFFF
    return f"{total:016x}"


def http_json(method: str, url: str, params=None, body=None, headers=None, timeout: float = 30) -> dict:
    if params:
        url += "?" + urllib.parse.urlencode(params)
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, method=method, headers={
        "Accept": "application/json", **({"Content-Type": "application/json"} if data else {}), **(headers or {})})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            answer = json.loads(r.read().decode(errors="replace") or "{}")
            return answer if isinstance(answer, dict) else {}
    except urllib.error.HTTPError as e:
        try:
            answer = json.loads(e.read().decode(errors="replace") or "{}")
        except ValueError:
            answer = {}
        return {**(answer if isinstance(answer, dict) else {}), "status_code": e.code}


def fetch_text(url: str) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": AGENT})
    with urllib.request.urlopen(req, timeout=30) as r:
        raw = r.read(5_000_000)
    for enc in ("utf-8-sig", "cp1252"):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            continue
    return raw.decode("latin-1")


class OpenSubs:
    def __init__(self, path: Path, http=http_json, fetch=fetch_text, clock=time.time):
        self.path, self.http, self.fetch, self.clock = Path(path), http, fetch, clock

    def _saved(self) -> dict:
        try:
            data = json.loads(self.path.read_text())
            return data if isinstance(data, dict) else {}
        except (OSError, ValueError):
            return {}

    def _save(self, data: dict) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(data))
        os.chmod(tmp, 0o600)
        tmp.replace(self.path)

    def connected(self) -> bool:
        return bool(self._saved().get("api_key"))

    def signed_in(self) -> bool:
        return bool(self._saved().get("username"))

    def secrets(self) -> list[str]:
        s = self._saved()
        return [v for v in (s.get("api_key"), s.get("password"), s.get("token")) if v]

    def disconnect(self) -> None:
        self.path.unlink(missing_ok=True)

    def _headers(self, key: str, token: str | None = None) -> dict:
        h = {"Api-Key": key, "User-Agent": AGENT}
        if token:
            h["Authorization"] = f"Bearer {token}"
        return h

    async def _call(self, method: str, path: str, params=None, body=None, key=None, auth=True) -> dict:
        saved = self._saved()
        key = key or saved.get("api_key")
        if not key:
            raise SubsError("OpenSubtitles isn't connected yet (the boss sends /opensubs).")
        token = await self._token(saved, key) if auth else None
        return await asyncio.to_thread(self.http, method, API + path, params, body, self._headers(key, token), 30)

    async def _token(self, saved: dict, key: str) -> str | None:
        if not saved.get("username"):
            return None
        if saved.get("token") and self.clock() - float(saved.get("token_at") or 0) < TOKEN_S:
            return saved["token"]
        answer = await asyncio.to_thread(self.http, "POST", API + "/login", None,
                                         {"username": saved["username"], "password": saved["password"]},
                                         self._headers(key), 30)
        if not answer.get("token"):
            return None   # sign-in failed: carry on with the key alone (5 a day)
        saved.update(token=answer["token"], token_at=self.clock())
        self._save(saved)
        return answer["token"]

    async def connect(self, api_key: str) -> None:
        answer = await self._call("GET", "/infos/languages", key=api_key, auth=False)
        if answer.get("status_code") in (401, 403):
            raise SubsError("OpenSubtitles didn't accept that API key.")
        if answer.get("status_code"):
            raise SubsError(f"OpenSubtitles answered with error {answer['status_code']}, try again later.")
        self._save({"api_key": api_key})

    async def login(self, username: str, password: str) -> int:
        """Free account: 20 downloads a day instead of 5. Returns the day's allowance."""
        saved = self._saved()
        if not saved.get("api_key"):
            raise SubsError("Send the API key first: /opensubs key YOUR-KEY")
        answer = await asyncio.to_thread(self.http, "POST", API + "/login", None,
                                         {"username": username, "password": password},
                                         self._headers(saved["api_key"]), 30)
        if not answer.get("token"):
            raise SubsError("OpenSubtitles didn't accept that username or password.")
        saved.update(username=username, password=password, token=answer["token"], token_at=self.clock())
        self._save(saved)
        return int((answer.get("user") or {}).get("allowed_downloads") or 20)

    async def search(self, fingerprint: str | None, name: str, lang: str) -> dict | None:
        params = {}
        if fingerprint:
            params["moviehash"] = fingerprint
        params.update(query=name.lower(), languages=API_LANG.get(lang, lang))
        answer = await self._call("GET", "/subtitles", params=params)
        if answer.get("status_code"):
            raise SubsError(_why(answer))
        best = None
        for item in answer.get("data") or []:
            a = item.get("attributes") or {}
            files = a.get("files") or []
            if not files:
                continue
            rank = (bool(a.get("moviehash_match")), int(a.get("download_count") or 0))
            if best is None or rank > best[0]:
                best = (rank, {"file_id": int(files[0]["file_id"]), "file_name": files[0].get("file_name") or "",
                               "exact": bool(a.get("moviehash_match"))})
        return best[1] if best else None

    async def download(self, file_id: int) -> tuple[str, int | None]:
        """The subtitle text, and how many downloads are left today."""
        answer = await self._call("POST", "/download", body={"file_id": int(file_id)})
        if answer.get("status_code") or not answer.get("link"):
            raise SubsError(_why(answer))
        text = await asyncio.to_thread(self.fetch, answer["link"])
        return text, answer.get("remaining")


def _why(answer: dict) -> str:
    code, msg = answer.get("status_code"), str(answer.get("message") or answer.get("errors") or "")
    if code in (406, 429) or "allowed" in msg.lower():
        reset = f" It resets in {answer['reset_time']}." if answer.get("reset_time") else ""
        return "Today's OpenSubtitles download limit is used up." + reset
    if code in (401, 403):
        return "OpenSubtitles didn't accept the key (the boss can send a new one with /opensubs)."
    return f"OpenSubtitles had a problem (error {code or '?'}), try again later."
