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

USER_COMMANDS = [   # 🗂️ the "/" menu: just the everyday ones (everything else is in /help and still works)
    ("start", "say hi to pochi 💕"),
    ("help", "what i can do, by topic ✨"),
    ("settings", "ur options 🎀"),
    ("info", "ur stats 📊"),
    ("status", "how long the line is ⏳"),
    ("audio", "just the sound, as mp3 🎧"),
    ("live", "record a live stream 🔴"),
    ("trim", "cut a video ✂️"),
    ("convert", "turn a video into mp4 🎬"),
    ("subs", "put subtitles on a video 💬"),
]

ADMIN_COMMANDS = USER_COMMANDS + [   # the rest of the boss's are in /help → 👑 Boss
    ("users", "who can use me 👥"),
    ("update", "get the newest me 🔄"),
    ("cookies", "update site logins 🍪"),
    ("seedr", "torrents through Seedr 🏴‍☠️"),
    ("opensubs", "subtitles from OpenSubtitles 💬"),
    ("discord", "fix link previews on Discord 🎮"),
    ("backup", "save a copy of my data 🗄️"),
]
