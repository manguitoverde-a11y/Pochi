"""Pochi's profile and '/' menus. The bot applies these itself at startup, so BotFather is only needed
for the profile picture. Friends see USER_COMMANDS; the boss sees ADMIN_COMMANDS in their own chat."""
from __future__ import annotations

NAME = "Pochi 💕"

# The "about" line on the profile (Telegram: 120 characters max).
SHORT_DESCRIPTION = "ur lil video grabber 🎀 send a link from tiktok, insta, x, reddit, youtube & more and i'll bring it back~"

# Shown in an empty chat before someone presses Start (512 max).
DESCRIPTION = ("kyaa~ i'm pochi! 💕\n"
               "send me a link and i'll grab the video or photos for u ✨\n"
               "works with tiktok, instagram, x, reddit, youtube, facebook and lots more.\n"
               "psst… i'm a private bot, only the boss's besties can use me 🎀")

USER_COMMANDS = [
    ("start", "say hi to pochi 💕"),
    ("help", "everything i can do ✨"),
    ("settings", "ur options 🎀"),
    ("info", "ur stats 📊"),
    ("status", "how long the line is ⏳"),
    ("audio", "just the sound, as mp3 🎧"),
    ("live", "record a live stream (3:30 max) 🔴"),
    ("livestop", "stop recording and send it ⏹"),
    ("trim", "cut a video ✂️"),
    ("convert", "turn a video into mp4 🎬"),
]

ADMIN_COMMANDS = USER_COMMANDS + [
    ("users", "who can use me 👥"),
    ("adduser", "let someone in ➕"),
    ("removeuser", "kick someone out ➖"),
    ("channel", "the share channel 📢"),
    ("cookies", "update site logins 🍪"),
    ("seedr", "torrents through Seedr 🏴‍☠️"),
    ("opensubs", "subtitles from OpenSubtitles 💬"),
    ("update", "get the newest me 🔄"),
    ("perf", "how each site is doing 📈"),
    ("report", "my week in numbers 📊"),
    ("backup", "save a copy of my data 🗄️"),
    ("label", "give a site its own caption 🏷️"),
    ("pfp", "change my profile picture (video or photo) 🖼️"),
]
