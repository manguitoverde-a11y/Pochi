"""🏴‍☠️ Torrents (boss only): a magnet goes to Seedr, Pochi watches its progress there, and once it's done the
finished files join Pochi's normal line (see sources/torrent.py). Waiting on Seedr never blocks other links.

Every step is in pochi-logs. Nothing about the torrent is kept but its name and where its status message is."""
from __future__ import annotations

import asyncio
import contextlib
import hashlib
import json
import logging
import secrets
import time
from pathlib import Path

from .core.models import kind_for_path
from .processors.archives import is_archive
from .opensubs import LANG_NAMES
from .processors.subtitles import is_subtitle, language_of, match
from .seedr import NotConnected, magnet_hash, magnet_name, pick_files, refusal
from .torrentinfo import select

log = logging.getLogger(__name__)

POLL_S = 20
STALL_S = 3 * 3600      # no progress for 3 hours: give up and free the space
MISSING_POLLS = 3       # not on Seedr at all for this many checks: it was dropped
KV = "torrents"
EVERYONE_KV = "torrents_everyone"
PER_FRIEND = 3          # torrents a friend can have in line at once (the boss: no limit)
SENDING_S = 6 * 3600   # a sent torrent still on Seedr after this long: deleted so the line moves
PICK_S = 30 * 60        # no answer to "what should I send?": the ticked files (the videos) go out
SHOWN = 20              # files listed in the picker at most

NOT_CONNECTED = "🏴‍☠️ Seedr isn't connected yet. Send /seedr to see how (once, with a token from Seedr's site)."


def _ascii(text: str) -> str:
    return text.encode("ascii", "replace").decode()


def torrent_key(info_hash: str, names: list[str], sub_style: str, sub_lang: str | None) -> str:
    """♻️ What a torrent delivery is remembered by: the torrent, the videos chosen and the subtitle setting.
    A one-way fingerprint (never the hash or names), like the cache keys of links. Subtitle files, folders and
    letter case don't change it; burned instead of attached does."""
    videos = sorted(Path(n).name.lower() for n in names if not is_subtitle(Path(n)))
    raw = "|".join([info_hash.lower(), *videos, sub_style or "", sub_lang or ""])
    return "torrent:" + hashlib.sha256(raw.encode()).hexdigest()[:32]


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
    if entry.get("pre"):
        text = (f"🏴‍☠️ {entry['name']}\nWhat should I get? You're choosing before downloading, so only the "
                "ticked files use Seedr space.\nTap files to tick them.")
    else:
        text = f"🏴‍☠️ {entry['name']}\nReady at Seedr ✅ What should I send?\nTap files to tick them."
    if any(is_archive(Path(o["name"])) for o in opts):
        text += "\n📦 Zips (and rar/7z) get unpacked: I send the videos inside."
    if entry.get("auto_subs"):
        name = LANG_NAMES.get(entry.get("lang"), "your")
        text += f"\n💬 I ticked {name} subtitles for {entry['auto_subs']} video(s)."
    if any(is_subtitle(Path(o["name"])) for o in opts):
        text += ("\n💬 Ticked subtitles go with their video: burned in, or as a file "
                 "(/settings → 💬 Style).")
    if len(opts) > SHOWN:
        text += f"\n(showing {SHOWN} of {len(opts)} files)"
    rows = []
    for i, o in enumerate(opts[:SHOWN]):
        mark = "🚫" if not o["ok"] else "☑️" if o["id"] in ticked else "☐"
        rows.append([(f"{mark} {short_name(o['name'])} · {size_text(o['size'])}", f"tp:t:{key}:{i}")])
    if any(o["ok"] and kind_for_path(Path(o["name"])) == "video" for o in opts):
        rows.append([("🎬 Just the videos", f"tp:v:{key}")])
    if entry.get("pre"):
        total = sum(o["size"] for o in opts if o["id"] in ticked)
        send = f"📥 Get selected ({len(ticked)} · {size_text(total)})"
    else:
        send = f"📥 Send selected ({len(ticked)})"
    rows.append([(send, f"tp:s:{key}"), ("🗑 Cancel", f"tp:x:{key}")])
    return text, rows


class Torrents:
    def __init__(self, seedr, db, api, start_job, clock=time.time, poll_s: float = POLL_S,
                 cap=lambda: 2_000_000_000, cleaner=None):
        self.seedr, self.db, self.api, self.start_job = seedr, db, api, start_job
        self.clock, self.poll_s, self.cap, self.cleaner = clock, poll_s, cap, cleaner
        self.lang_for = None   # async (user_id) -> "en"/"es"/"pt": their 💬 subtitle language
        self.list_files = None  # async (magnet) -> file list from the caches (torrentinfo.file_list), or None
        self.pending: list[dict] = []
        self._wake = asyncio.Event()
        self._last_sent = float("-inf")   # when the last torrent's files started coming down from Seedr

    # ♻️ async (entry, names) -> None, or a coroutine function that sends Telegram's copy (set by the app)
    cached = None

    async def _from_cache(self, entry: dict, names: list[str], text: str) -> bool:
        """The same torrent, files and subtitle setting already delivered: Seedr is skipped entirely."""
        entry["names"] = list(names)   # what the delivery will be remembered by (see torrent_key)
        if self.cached is None:
            return False
        try:
            send = await self.cached(entry, names)
        except Exception:
            log.exception("Torrent: checking the cache failed")
            return False
        if not send:
            return False
        log.info("Torrent: already sent before, sending Telegram's copy (Seedr skipped)")
        if entry in self.pending:
            self.pending.remove(entry)
        await self._save()
        await self._say(entry, text)   # before the job starts: its own status takes over from here
        await send()
        await self._start_next()
        return True

    async def load(self) -> None:
        with contextlib.suppress(Exception):
            self.pending = json.loads(await self.db.kv_get(KV) or "[]")
        for e in self.pending:   # saved before the line existed: they were at Seedr
            e.setdefault("state", "seedr")
            e.setdefault("full", 0)

    async def _save(self) -> None:
        await self.db.kv_set(KV, json.dumps(self.pending))

    async def _say(self, entry: dict, text: str, buttons=None) -> None:
        with contextlib.suppress(Exception):
            await self.api.edit_text(entry["chat"], entry["status"], f"🏴‍☠️ {entry['name']}\n{text}", buttons=buttons)

    async def _end(self, entry: dict, text: str) -> None:
        """🧹 It ended without files: say why, then the status message and the magnet go after a minute."""
        await self._say(entry, text)
        await self._tidy(entry["chat"], entry.get("status"), entry.get("message"))

    async def _tidy(self, chat: int, *ids) -> None:
        if self.cleaner is not None:
            with contextlib.suppress(Exception):
                await self.cleaner.later(chat, *[i for i in ids if i])

    async def _reply(self, chat_id: int, message_id: int, text: str) -> None:
        mid = await self.api.send_text(chat_id, text, reply_to=message_id)
        await self._tidy(chat_id, mid, message_id)

    async def _show_picker(self, entry: dict) -> None:
        text, rows = picker_view(entry)
        with contextlib.suppress(Exception):
            await self.api.edit_text(entry["chat"], entry["status"], text, buttons=rows)

    async def _send(self, entry: dict, files: list[int]) -> None:
        # It stays in the line ("sending") until its files are down and its folder is gone from Seedr:
        # only then does the next torrent go in (one at a time, Seedr's space is small).
        entry.update(state="sending", sent_at=self.clock())
        await self._save()
        self._last_sent = self.clock()
        self._wake.set()   # the next one in line may fit now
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
        if entry.get("select"):   # 📋 chosen before downloading: those go out, no second question
            chosen = self._chosen(entry["select"], files)
            if chosen:
                if len(files) > len(chosen):
                    log.info("Torrent: Seedr ignored the file choice (downloaded everything), sending only the chosen")
                await self._send(entry, chosen)
                return
        opts, ticked, auto = await self._options(entry, files)
        if not any(o["ok"] for o in opts):
            log.info("Torrent: nothing in it fits on Telegram, deleted from Seedr")
            with contextlib.suppress(Exception):
                await self.seedr.delete("folder", folder_id)
            await self._end(entry, "Everything in it is too big to send on Telegram, so I deleted it from Seedr.")
            self.pending.remove(entry)
            return
        if len(opts) == 1:
            await self._send(entry, [opts[0]["id"]])
            return
        entry.update(state="picking", options=opts, ticked=ticked, ready_at=self.clock(),
                     key=secrets.token_hex(3), auto_subs=len(auto))
        log.info("Torrent: %d files in it, asking the boss what to send", len(opts))
        await self._show_picker(entry)

    async def _options(self, entry: dict, files: list[dict]):
        opts, ticked = options_for(files, self.cap())
        auto = await self._subs_for(entry, files, ticked)
        if auto:
            ticked += auto
            rank = {fid: i for i, fid in enumerate(ticked)}
            opts.sort(key=lambda o: (0, rank[o["id"]]) if o["id"] in rank else (1, 0))
        return opts, ticked, auto

    @staticmethod
    def _chosen(paths: list[str], files: list[dict]) -> list[int]:
        by_path = {f["name"]: int(f["folder_file_id"]) for f in files}
        by_base = {Path(f["name"]).name: int(f["folder_file_id"]) for f in files}
        out = []
        for p in paths:
            fid = by_path.get(p) or by_base.get(Path(p).name)
            if fid is not None and fid not in out:
                out.append(fid)
        return out

    async def _pre_pick(self, entry: dict, listed: list[dict]) -> None:
        """📋 The file list came from the caches: choose now, so Seedr only gets what's wanted."""
        files = [{"folder_file_id": f["index"], "name": f["path"], "size": f["size"]} for f in listed]
        limit = None
        with contextlib.suppress(Exception):
            used, total_space = await self.seedr.space()
            limit = (total_space - used) if total_space else None
        whole = sum(int(f["size"] or 0) for f in files)
        if limit is not None and whole > limit:
            # Seedr always takes the WHOLE torrent, even when fewer files are picked: it would refuse it
            log.info("Torrent: %s in total, Seedr has %s free: too big, not asking", size_text(whole), size_text(limit))
            self.pending.remove(entry)
            await self._save()
            await self._end(entry, f"This torrent is {size_text(whole)} in total, and your Seedr has "
                                   f"{size_text(limit)} free.\nSeedr always takes the whole torrent, even if you "
                                   "pick fewer files, so it won't fit.\n💡 Look for a smaller one (a single "
                                   "episode instead of the season), or more Seedr space.")
            await self._start_next()
            return
        opts, ticked, auto = await self._options(entry, files)
        entry.update(state="choosing", pre=True, options=opts, ticked=ticked, ready_at=self.clock(),
                     key=secrets.token_hex(3), auto_subs=len(auto), limit=limit)
        log.info("Torrent: %d files in it, asking what to get before downloading", len(opts))
        await self._show_picker(entry)

    async def _choose(self, entry: dict, ids: list[int]) -> None:
        """Chosen: into the line, with a magnet that asks for only those files."""
        by_id = {o["id"]: o for o in entry["options"]}
        entry.update(state="waiting", select=[by_id[i]["name"] for i in ids if i in by_id],
                     magnet=select(entry["magnet"], ids))
        for k in ("options", "ticked", "key", "pre"):
            entry.pop(k, None)
        log.info("Torrent: %d file(s) chosen before downloading", len(ids))
        if await self._from_cache(entry, entry["select"], "Got it! I already have these, sending them now…"):
            return
        await self._say(entry, "Got it! Sending it to Seedr…")
        await self._save()
        await self._start_next()
        await self._show_line()
        self._wake.set()

    async def _subs_for(self, entry: dict, files: list[dict], ticked: list[int]) -> list[int]:
        """💬 Subtitles in the person's language, each paired with its ticked video (ticked for them)."""
        if self.lang_for is None:
            return []
        with contextlib.suppress(Exception):
            entry["lang"] = await self.lang_for(entry["user"])
        lang = entry.get("lang")
        by_id = {int(f["folder_file_id"]): f for f in files}
        videos = [Path(by_id[i]["name"]) for i in ticked if i in by_id and kind_for_path(Path(by_id[i]["name"])) == "video"]
        subs = sorted((Path(f["name"]) for f in files
                       if is_subtitle(Path(f["name"])) and language_of(Path(f["name"])) == lang
                       and 0 < int(f.get("size") or 0) <= self.cap()), key=lambda p: str(p).lower())
        pairs = match(videos, subs) if lang else {}
        ids = {str(Path(f["name"])): int(f["folder_file_id"]) for f in files}
        return [ids[str(pairs[v])] for v in videos if v in pairs]

    async def tap(self, data: str, user_id: int, is_boss: bool) -> str:
        """A picker button. Returns the little note Telegram shows at the top."""
        parts = (data or "").split(":")
        if len(parts) < 3 or parts[0] != "tp":
            return "That button is old."
        entry = next((e for e in self.pending if e.get("state") in ("picking", "choosing")
                      and e.get("key") == parts[2]), None)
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
        if action in ("v", "s"):
            if action == "v":
                order = sorted((o["id"] for o in opts if o["ok"] and kind_for_path(Path(o["name"])) == "video"),
                               key=lambda i: next(o["name"] for o in opts if o["id"] == i))
            else:
                order = [o["id"] for o in opts if o["id"] in set(entry["ticked"])]
            if not order:
                return "Tick at least one file first."
            if entry.get("pre"):
                total = sum(o["size"] for o in opts if o["id"] in set(order))
                if entry.get("limit") and total > entry["limit"]:
                    return (f"That's {size_text(total)}, too big for your Seedr ({size_text(entry['limit'])}). "
                            "Untick some.")
                await self._choose(entry, order)
                return "Getting them!"
            await self._send(entry, order)
            return "Sending the videos" if action == "v" else "Sending!"
        if action == "x" and entry.get("pre"):
            log.info("Torrent: cancelled before downloading")
            self.pending.remove(entry)
            await self._save()
            await self._end(entry, "Cancelled.")
            return "Cancelled"
        if action == "x":
            with contextlib.suppress(Exception):
                await self.seedr.delete("folder", entry["folder"])
            log.info("Torrent: cancelled by the boss, deleted from Seedr")
            self.pending.remove(entry)
            await self._save()
            await self._end(entry, "Cancelled, and deleted from Seedr.")
            return "Cancelled"
        return "That button is old."

    async def everyone(self) -> bool:
        return await self.db.kv_get(EVERYONE_KV) == "1"

    async def set_everyone(self, value: bool) -> None:
        await self.db.kv_set(EVERYONE_KV, "1" if value else "0")
        log.info("Torrents: %s", "everyone can use them" if value else "boss only")

    async def allowed(self, user_id: int, is_boss: bool) -> bool:
        return is_boss or await self.everyone()

    def _busy(self) -> bool:
        return any(e.get("state") in ("seedr", "picking", "sending") for e in self.pending)

    def _waiting(self) -> list[dict]:
        return [e for e in self.pending if e.get("state") == "waiting"]

    async def add(self, magnet: str, chat_id: int, user_id: int, message_id: int, is_boss: bool = False,
                  note: str | None = None) -> None:
        """Into the torrent line; the first one goes to Seedr right away (one there at a time)."""
        if not self.seedr.connected():
            await self._reply(chat_id, message_id, NOT_CONNECTED)
            return
        if not is_boss and sum(e["user"] == user_id for e in self.pending) >= PER_FRIEND:
            await self._reply(chat_id, message_id, f"🏴‍☠️ You already have {PER_FRIEND} torrents in line. "
                                                   "Send this one when one of them is done.")
            return
        entry = {"name": magnet_name(magnet)[:120], "magnet": magnet, "state": "waiting", "boss": is_boss,
                 "hash": magnet_hash(magnet), "task": None, "chat": chat_id, "user": user_id,
                 "message": message_id, "logged": -1, "pct": -1, "missing": 0, "full": 0}
        waiting = self._waiting()
        spot = len(waiting)
        if is_boss:   # 👑 the boss goes ahead of friends who are waiting
            spot = next((i for i, e in enumerate(waiting) if not e.get("boss")), len(waiting))
        after = waiting[spot - 1] if spot else None
        idx = (self.pending.index(after) + 1) if after else (self.pending.index(waiting[0]) if waiting else
                                                             len(self.pending))
        self.pending.insert(idx, entry)
        if self.list_files is not None:   # 📋 what's inside, before Seedr downloads anything
            first = f"{note}\n" if note else ""   # 💕 Pochi's moment line, now and then
            entry["status"] = await self.api.send_text(chat_id, f"{first}🏴‍☠️ {entry['name']}\nLooking inside the torrent…",
                                                       reply_to=message_id)
            listed = None
            with contextlib.suppress(Exception):
                listed = await self.list_files(magnet)
            if listed and len(listed) > 1:
                await self._pre_pick(entry, listed)
                await self._save()
                return
            if listed and await self._from_cache(entry, [listed[0]["path"]], "I already have this one, sending it now…"):
                return
        busy = self._busy()
        pos = self._waiting().index(entry) + (1 if busy else 0)
        text = "Sending it to Seedr…" if pos == 0 else f"#{pos} in the torrent line (I'll update this)"
        if entry.get("status"):
            await self._say(entry, text)
        else:
            entry["status"] = await self.api.send_text(chat_id, f"🏴‍☠️ {entry['name']}\n{text}", reply_to=message_id)
        log.info("Torrent: in line (%d waiting)", len(self._waiting()))
        await self._save()
        await self._start_next()
        await self._show_line()
        self._wake.set()

    async def _start_next(self) -> None:
        """When Seedr is empty (nothing downloading, waiting to be picked or coming down), the next goes."""
        if self._busy():
            return
        waiting = self._waiting()
        if not waiting:
            return
        entry = waiting[0]
        try:
            answer = await self.seedr.add_magnet(entry["magnet"])
        except NotConnected:
            self.pending.remove(entry)
            await self._save()
            await self._end(entry, NOT_CONNECTED[2:])
            return
        except Exception as e:
            log.info("Torrent: couldn't reach Seedr (%s), it stays in line", _ascii(str(e))[:120])
            return
        if answer.get("status_code") or answer.get("result") not in (None, True):
            why = refusal(answer)
            # Still room coming? (one waiting for the boss to pick, or one sent in the last hour that's
            # still coming down from Seedr.) Otherwise it just doesn't fit in Seedr's space.
            others = any(e.get("state") == "picking" for e in self.pending) or \
                self.clock() - self._last_sent < 3600
            if ("space" in why.lower() or "queue" in why.lower()) and others:
                entry["full"] += 1
                if entry["full"] == 1:
                    log.info("Torrent: Seedr is full, it waits until there's room")
                    await self._say(entry, "Waiting for space on Seedr (another torrent is still there). "
                                           "I'll send it as soon as there's room.")
                await self._save()
                return
            log.info("Torrent: Seedr refused it (%s)", _ascii(why)[:160])
            self.pending.remove(entry)
            await self._save()
            await self._end(entry, why)
            await self._start_next()
            return
        entry.update(state="seedr", task=answer.get("user_torrent_id") or answer.get("id")
                     or (answer.get("task") or {}).get("id"),
                     name=str(answer.get("title") or answer.get("name") or entry["name"])[:120],
                     hash=(answer.get("torrent_hash") or entry["hash"]).lower(), moved_at=self.clock())
        entry.pop("magnet", None)   # it's at Seedr now: the link isn't kept
        await self._save()
        log.info("Torrent: added to Seedr (#%s)", (entry.get("hash") or "??????")[:6])   # 🔒 no names in the log
        await self._say(entry, "At Seedr: starting… (I'll update this)")

    async def _show_line(self) -> None:
        busy = self._busy()
        for i, e in enumerate(self._waiting()):
            pos = i + (1 if busy else 0)
            if pos and e.get("shown") != pos and not e["full"]:
                e["shown"] = pos
                await self._say(e, f"#{pos} in the torrent line (I'll update this)")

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
        if not any(e.get("state") != "waiting" for e in self.pending):
            await self._start_next()
            await self._show_line()
            return
        try:
            tasks = await self.seedr.tasks()
            folders = None
        except Exception as e:
            log.info("Torrent: couldn't check Seedr (%s), trying again soon", _ascii(str(e))[:120])
            return
        now = self.clock()
        for entry in list(self.pending):
            if entry.get("state") == "waiting":
                continue
            if entry.get("state") == "sending":   # coming down to the Pi: done once its folder is gone
                if folders is None:
                    try:
                        folders = await self.seedr.root_folders()
                    except Exception:
                        continue
                if all(str(f.get("id")) != str(entry["folder"]) for f in folders):
                    log.info("Torrent: finished and gone from Seedr, the next one can go")
                    self.pending.remove(entry)
                elif now - entry["sent_at"] > SENDING_S:
                    log.warning("Torrent: still on Seedr after 6 hours, deleting it so the line moves")
                    with contextlib.suppress(Exception):
                        await self.seedr.delete("folder", entry["folder"])
                    self.pending.remove(entry)
                continue
            if entry.get("state") == "choosing":
                if now - entry["ready_at"] > PICK_S:
                    log.info("Torrent: no answer in 30 minutes, getting the ticked files")
                    order = [o["id"] for o in entry["options"] if o["id"] in set(entry["ticked"])]
                    if order:
                        await self._choose(entry, order)
                    else:
                        self.pending.remove(entry)
                        await self._end(entry, "Nothing was ticked, so I let it go.")
                continue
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
                        await self._end(entry, "Nothing was ticked, so I deleted it from Seedr.")
                continue
            running = self._find(tasks, entry)
            state = str((running or {}).get("state") or "").lower()
            if running is not None and state in ("error", "failed"):
                log.warning("Torrent: Seedr couldn't download it")
                with contextlib.suppress(Exception):
                    await self.seedr.delete("torrent", running["id"])
                await self._end(entry, "Seedr couldn't download it (" +
                                str(running.get("error_detail") or running.get("error") or "no reason given")[:80] + ").")
                self.pending.remove(entry)
                continue
            finished_in = (running or {}).get("folder_created_id") or (
                (running or {}).get("folder_id") if state in ("finished", "completed", "done") else None)
            if running is not None and finished_in and state in ("finished", "completed", "done", ""):
                if entry["logged"] < 100:
                    entry["logged"] = 100
                    log.info("Torrent: at Seedr 100%")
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
                    await self._end(entry, f"Stuck at {entry['pct']}% for 3 hours (not enough people sharing it), "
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
                await self._end(entry, "Seedr dropped it (removed there, or the link was bad).")
                self.pending.remove(entry)
        await self._save()
        await self._start_next()   # something finished: the next in line may go now
        await self._show_line()

    async def loop(self, stop: asyncio.Event) -> None:
        while not stop.is_set():
            self._wake.clear()
            await self.check_once()
            waits = [asyncio.ensure_future(stop.wait()), asyncio.ensure_future(self._wake.wait())]
            await asyncio.wait(waits, timeout=self.poll_s if self.pending else 3600,
                               return_when=asyncio.FIRST_COMPLETED)
            for w in waits:
                w.cancel()
