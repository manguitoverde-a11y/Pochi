"""Everything handlers need, passed to aiogram as workflow data (`app`)."""
from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Any

from ..config import Settings


@dataclass
class AppState:
    settings: Settings
    db: Any
    queue: Any
    source_router: Any
    ig_guard: Any
    sessions: Any
    api: Any
    versions: dict[str, str] = field(default_factory=dict)
    redactor: Any = None
    access: Any = None   # bot.users.AccessList
    prefs: Any = None    # bot.prefs.Prefs
    sharing: Any = None  # bot.sharing.Sharing
    runner: Any = None   # engines.runner.SubprocessRunner (for /update)
    ai: Any = None           # ai.switch.AiSwitch (🧠 experimental)
    big: Any = None          # bigfiles.BigFiles (🚀 big files: Pochi's own Telegram server)
    blur: Any = None         # bot.blur.BlurOffers (🕵️‍♀️ per-video blur button)
    inline: Any = None       # bot.inline.InlinePicks (📲 "@pochi <link>" in any chat)
    cleaner: Any = None      # bot.autodelete.Cleaner (to tidy messages sent outside a handler's reply)
    live_stops: Any = None   # core.livestop.LiveStops (⏹ Stop and send / /livestop)
    pairer: Any = None   # bot.pairing.Pairer (a forwarded video + its /trim comment)
    torrents: Any = None     # torrents.Torrents (🏴‍☠️ magnets through Seedr, boss only)
    seedr: Any = None        # seedr.Seedr
    discord: Any = None      # discord.client.DiscordFront (🎮 the silent link fixer)
    on_language: Any = None  # async (lang) -> None: 🌐 Telegram menus follow the boss's language
    opensubs: Any = None     # opensubs.OpenSubs (💬 subtitles from OpenSubtitles.com)
    findsubs: Any = None     # findsubs.FindSubs (the 💬 Find subtitles button)
    buttons: Any = None      # bot.buttons.Buttons (🔘 the one rule for buttons under downloads)
    audio: Any = None        # bot.audio_button.AudioButton (🎧 Just the audio under YouTube videos)
    reddit_line: Any = None  # guards.reddit.RedditLine (🟧 Reddit links wait out a pause, spaced)
    request_restart: Any = None   # callable: stop polling and exit so systemd restarts the bot
    started_at: float = field(default_factory=time.time)
