"""🧲 Torrents (boss only): a magnet goes to Seedr, Pochi watches its progress there, and once it's done the
finished files join Pochi's normal line (see sources/torrent.py). Waiting on Seedr never blocks other links.

Every step is in pochi-logs. Nothing about the torrent is kept but its name and where its status message is."""
from __future__ import annotations

import asyncio
import contextlib
import json
import logging
import secrets
import time
from pathlib import Path

from .core.models import kind_for_path
from .processors.subtitles import is_subtitle
from .seedr import NotConnected, magnet_hash, magnet_name, pick_files, refusal

log = logging.getLogger(__name__)

POLL_S = 20
STALL_S = 3 * 3600      # no progress for 3 hours: give up and free the space
MISSING_POLLS = 3       # not on Seedr at all for this many checks: it was dropped
KV = "torrents"
EVERYONE_KV = "torrents_everyone"
PER_FRIEND = 1          # torrents a friend can have waiting at once (the free Seedr does one at a time)
PICK_S = 30 * 60        # no answer to "what should I send?": the ticked files (the videos) go out
SHOWN = 20              # files listed in the picker at most

NOT_CONNECTED = "🧲 Seedr isn't connected yet. Send /seedr to see how (once, with a token from Seedr's site)."


def _ascii(text: str) -> str:
    return text.encode("ascii", "replace").decode()


def size_text(n: int) -> str:
    for unit, step in (("GB", 1e9), ("MB", 1e6), ("KB", 1e3)):
        if n >= step:
            v = f"{n / step:.1f}".rstrip("0").rstrip(".")
            return f"{v} {unit}"
    return f"{n} B"


def short_name(name: str, width: int = 28) -> str:
    """'Show/Season 1/S01E01.mkv' -> 'S01E01.mkv', long names cut in the middle of the stem."""
    base = Path(name).name
    if len(base) <= width:
        return base
    ext = Path(base).suffix[:6]
    return base[:width - len(ext) - 1] + "…" + ext


def options_for(files: list[dict], cap: int) -> tuple[list[dict], list[int]]:
    """The picker's list (videos ticked first, then the rest, then what's too big) and the ticked ids."""
    ticked = [int(f["folder_file_id"]) for f in pick_files(files, cap)]
    opts = [{"id": int(f["folder_file_id"]), "name": f["name"], "size": int(f.get("size") or 0)} for f in files]
    for o in opts:
        o["ok"] = 0 < o["size"] <= cap
    rank = {fid: i for i, fid in enumerate(ticked)}
    opts.sort(key=lambda o: (0, rank[o["id"]], "") if o["id"] in rank
              else (1, -o["size"], o["name"]) if o["ok"] else (2, -o["size"], o["name"]))
    return opts, ticked


def picker_view(entry: dict) -> tuple[str, list]:
    key, opts, ticked = entry["key"], entry["options"], set(entry["ticked"])
    text = f"🧲 {entry['name']}\nReady at Seedr ✅ What should I send?\nTap files to tick them."
    if any(is_subtitle(Path(o["name"])) for o in opts):
        text += ("\n💬 Tick a subtitle file to burn it into its video (it shows everywhere, "
                 "but takes a while: roughly as long as the video).")
    if len(opts) > SHOWN:
        text += f"\n(showing {SHOWN} of {len(opts)} files)"
    rows = []
    for i, o in enumerate(opts[:SHOWN]):
        mark = "🚫" if not o["ok"] else "☑️" if o["id"] in ticked else "☐"
        rows.append([(f"{mark} {short_name(o['name'])} · {size_text(o['size'])}", f"tp:t:{key}:{i}")])
    if any(o["ok"] and kind_for_path(Path(o["name"])) == "video" for o in opts):
        rows.append([("🎬 Just the videos", f"tp:v:{key}")])
    rows.append([(f"📥 Send selected ({len(ticked)})", f"tp:s:{key}"), ("🗑 Cancel", f"tp:x:{key}")])
    return text, rows


class Torrents:
    def __init__(self, seedr, db, api, start_job, clock=time.time, poll_s: float = POLL_S,
                 cap=lambda: 1_500_000_000):
        self.seedr, self.db, self.api, self.start_job = seedr, db, api, start_job
        self.clock, self.poll_s, self.cap = clock, poll_s, cap
        self.pending: list[dict] = []
        self._wake = asyncio.Event()

    async def load(self) -> None:
        with contextlib.suppress(Exception):
            self.pending = json.loads(await self.db.kv_get(KV) or "[]")

    async def _save(self) -> None:
        await self.db.kv_set(KV, json.dumps(self.pending))

    async def _say(self, entry: dict, text: str, buttons=None) -> None:
        with contextlib.suppress(Exception):
            await self.api.edit_text(entry["chat"], entry["status"], f"🧲 {entry['name']}\n{text}", buttons=buttons)

    async def _show_picker(self, entry: dict) -> None:
        text, rows = picker_view(entry)
        with contextlib.suppress(Exception):
            await self.api.edit_text(entry["chat"], entry["status"], text, buttons=rows)

    async def _send(self, entry: dict, files: list[int]) -> None:
        if entry in self.pending:
            self.pending.remove(entry)
        await self._save()
        log.info("Torrent: sending %d file(s), joining the torrent line", len(files))
        await self._say(entry, f"Sending {len(files)} file(s)… ⏳")
        await self.start_job(entry, entry["folder"], files)

    async def _ready(self, entry: dict, folder_id: int) -> None:
        """Done at Seedr: one file goes straight out; several: the boss picks (videos ticked)."""
        try:
            files = await self.seedr.all_files(folder_id)
        except Exception as e:
            log.info("Torrent: couldn't list its files (%s), trying again soon", _ascii(str(e))[:120])
            return
        entry["folder"] = folder_id
        log.info("Torrent: done at Seedr")
        opts, ticked = options_for(files, self.cap())
        if not any(o["ok"] for o in opts):
            log.info("Torrent: nothing in it fits on Telegram, deleted from Seedr")
            with contextlib.suppress(Exception):
                await self.seedr.delete("folder", folder_id)
            await self._say(entry, "Everything in it is too big to send on Telegram, so I deleted it from Seedr.")
            self.pending.remove(entry)
            return
        if len(opts) == 1:
            await self._send(entry, [opts[0]["id"]])
            return
        entry.update(state="picking", options=opts, ticked=ticked, ready_at=self.clock(),
                     key=secrets.token_hex(3))
        log.info("Torrent: %d files in it, asking the boss what to send", len(opts))
        await self._show_picker(entry)

    async def tap(self, data: str, user_id: int, is_boss: bool) -> str:
        """A picker button. Returns the little note Telegram shows at the top."""
        parts = (data or "").split(":")
        if len(parts) < 3 or parts[0] != "tp":
            return "That button is old."
        entry = next((e for e in self.pending if e.get("state") == "picking" and e.get("key") == parts[2]), None)
        if entry is None:
            return "That torrent isn't waiting anymore."
        if not is_boss and entry["user"] != user_id:
            return "That torrent is not yours."
        action, opts = parts[1], entry["options"]
        if action == "t" and len(parts) == 4 and parts[3].isdigit() and int(parts[3]) < len(opts):
            o = opts[int(parts[3])]
            if not o["ok"]:
                return f"{short_name(o['name'])} is too big for Telegram."
            ticked = entry["ticked"]
            if o["id"] in ticked:
                ticked.remove(o["id"])
                note = f"Unticked {short_name(o['name'])}"
            else:
                ticked.append(o["id"])
                note = f"Ticked {short_name(o['name'])}"
            await self._save()
            await self._show_picker(entry)
            return note
        if action == "v":
            ids = [o["id"] for o in opts if o["ok"] and kind_for_path(Path(o["name"])) == "video"]
            await self._send(entry, sorted(ids, key=lambda i: next(o["name"] for o in opts if o["id"] == i)))
            return "Sending the videos"
        if action == "s":
            if not entry["ticked"]:
                return "Tick at least one file first."
            order = [o["id"] for o in opts if o["id"] in set(entry["ticked"])]
            await self._send(entry, order)
            return "Sending!"
        if action == "x":
            with contextlib.suppress(Exception):
                await self.seedr.delete("folder", entry["folder"])
            log.info("Torrent: cancelled by the boss, deleted from Seedr")
            self.pending.remove(entry)
            await self._save()
            await self._say(entry, "Cancelled, and deleted from Seedr.")
            return "Cancelled"
        return "That button is old."

    async def everyone(self) -> bool:
        return await self.db.kv_get(EVERYONE_KV) == "1"

    async def set_everyone(self, value: bool) -> None:
        await self.db.kv_set(EVERYONE_KV, "1" if value else "0")
        log.info("Torrents: %s", "everyone can use them" if value else "boss only")

    async def allowed(self, user_id: int, is_boss: bool) -> bool:
        return is_boss or await self.everyone()

    async def add(self, magnet: str, chat_id: int, user_id: int, message_id: int, is_boss: bool = False) -> None:
        if not is_boss and sum(e["user"] == user_id for e in self.pending) >= PER_FRIEND:
            await self.api.send_text(chat_id, "🧲 Only one torrent at a time, please, yours is still going. "
                                              "Send this one when it's done.", reply_to=message_id)
            return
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
        if answer.get("status_code") or answer.get("result") not in (None, True):
            log.info("Torrent: Seedr refused it (%s)", _ascii(refusal(answer))[:160])
            await self.api.send_text(chat_id, "🧲 " + refusal(answer), reply_to=message_id)
            return
        name = str(answer.get("title") or answer.get("name") or magnet_name(magnet))[:120]
        task = answer.get("user_torrent_id") or answer.get("id") or (answer.get("task") or {}).get("id")
        status = await self.api.send_text(chat_id, f"🧲 {name}\nAt Seedr: starting… (I'll update this)",
                                          reply_to=message_id)
        now = self.clock()
        self.pending.append({"name": name, "task": task,
                             "hash": (answer.get("torrent_hash") or magnet_hash(magnet)).lower(),
                             "chat": chat_id, "user": user_id, "message": message_id, "status": status,
                             "logged": -1, "pct": -1, "moved_at": now, "missing": 0})
        await self._save()
        log.info("Torrent: added to Seedr (%s)", _ascii(name))
        self._wake.set()

    def _find(self, items: list, entry: dict):
        for it in items or []:
            if entry.get("task") is not None and str(it.get("id")) == str(entry["task"]):
                return it
        for it in items or []:
            if (entry["hash"] and str(it.get("hash", "")).lower() == entry["hash"]) or it.get("name") == entry["name"]:
                return it
        return None

    async def check_once(self) -> None:
        if not self.pending:
            return
        try:
            tasks = await self.seedr.tasks()
            folders = None
        except Exception as e:
            log.info("Torrent: couldn't check Seedr (%s), trying again soon", _ascii(str(e))[:120])
            return
        now = self.clock()
        for entry in list(self.pending):
            if entry.get("state") == "picking":
                if now - entry["ready_at"] > PICK_S:
                    log.info("Torrent: no answer in 30 minutes, sending the ticked files")
                    if entry["ticked"]:
                        order = [o["id"] for o in entry["options"] if o["id"] in set(entry["ticked"])]
                        await self._send(entry, order)
                    else:
                        with contextlib.suppress(Exception):
                            await self.seedr.delete("folder", entry["folder"])
                        self.pending.remove(entry)
                        await self._say(entry, "Nothing was ticked, so I deleted it from Seedr.")
                continue
            running = self._find(tasks, entry)
            state = str((running or {}).get("state") or "").lower()
            if running is not None and state in ("error", "failed"):
                log.warning("Torrent: Seedr couldn't download it")
                with contextlib.suppress(Exception):
                    await self.seedr.delete("torrent", running["id"])
                await self._say(entry, "Seedr couldn't download it (" +
                                str(running.get("error_detail") or running.get("error") or "no reason given")[:80] + ").")
                self.pending.remove(entry)
                continue
            finished_in = (running or {}).get("folder_created_id") or (
                (running or {}).get("folder_id") if state in ("finished", "completed", "done") else None)
            if running is not None and finished_in and state in ("finished", "completed", "done", ""):
                if entry["logged"] < 100:
                    entry["logged"] = 100
                    log.info("Torrent: at Seedr 100%%")
                await self._ready(entry, finished_in)
                continue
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
            if folders is None:
                try:
                    folders = await self.seedr.root_folders()
                except Exception:
                    folders = []
            done = self._find([{k: v for k, v in f.items() if k != "id"} | {"fid": f["id"]} for f in folders], entry)
            if done is not None:
                done = {"id": done["fid"]}
                await self._ready(entry, done["id"])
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
