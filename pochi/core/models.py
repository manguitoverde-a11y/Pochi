"""Core data types shared by every layer."""
from __future__ import annotations

import secrets
import string
from dataclasses import dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING, Awaitable, Callable, Literal

if TYPE_CHECKING:  # pragma: no cover
    from ..config import Settings
    from ..engines.http import HttpClient
    from ..engines.runner import Runner
    from ..guards.instagram import InstagramGuard
    from ..guards.session import SessionState

MediaKind = Literal["video", "photo", "animation", "audio", "document"]
JobKind = Literal["link", "trim", "convert"]
JobStatus = Literal["queued", "running", "done", "failed"]

_EXT = {
    "video": {"mp4", "mov", "webm", "mkv", "m4v", "avi", "flv", "ts"},
    "photo": {"jpg", "jpeg", "png", "webp", "heic"},
    "animation": {"gif"},
    "audio": {"m4a", "mp3", "opus", "ogg", "aac", "flac", "wav"},
}


def kind_for_path(path: Path) -> MediaKind | None:
    ext = Path(path).suffix.lower().lstrip(".")
    for kind, exts in _EXT.items():
        if ext in exts:
            return kind  # type: ignore[return-value]
    return None


@dataclass
class MediaItem:
    path: Path
    kind: MediaKind
    # videos: sent along so Telegram shows the length and a preview (never 0:00 and a black box)
    duration: int | None = None
    width: int | None = None
    height: int | None = None
    thumb: Path | None = None


@dataclass
class FetchResult:
    items: list[MediaItem]
    caption: str
    source: str
    cache_keys: list[str] = field(default_factory=list)  # extra keys, e.g. a resolved share link


@dataclass
class Job:
    id: str
    user_id: int
    chat_id: int
    message_id: int
    kind: JobKind
    payload: dict
    site: str
    status: JobStatus = "queued"
    attempts: int = 0
    status_message_id: int | None = None
    created_at: float = 0.0


_ALPHABET = string.ascii_uppercase + string.digits


def new_job_id() -> str:
    return "".join(secrets.choice(_ALPHABET) for _ in range(6))


@dataclass
class JobContext:
    job: Job
    workdir: Path
    settings: "Settings"
    runner: "Runner"
    ig_guard: "InstagramGuard"
    sessions: "SessionState"
    http: "HttpClient"
    report: Callable[[str], Awaitable[None]] = field(default=None)  # type: ignore[assignment]
    progress: Callable[[float], Awaitable[None]] | None = None    # percentage for the status message
    more_time: Callable[[float], None] | None = None   # slow work: give the job this many more seconds
    low_priority: bool = False   # the slow line (torrents): ffmpeg runs "nice", so other downloads stay quick
    keep_codecs: bool = False    # torrents: HEVC/H.264 are only repackaged, never rebuilt (seconds, not an hour)
    allow_parts: bool = False    # /live: past the limit it goes out in parts instead of failing


def lane_of(job: "Job") -> str:
    """'live' for /live, 'torrent' for the slow line (torrents and subtitle burns), 'main' for the rest."""
    if job.kind == "live":
        return "live"
    return "torrent" if job.site == "torrent" or job.kind == "subs" else "main"
