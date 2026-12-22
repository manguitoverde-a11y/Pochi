"""Pochi's profile and '/' menus. The bot applies these itself at startup, so BotFather is only needed
for the profile picture. Friends see USER_COMMANDS; the boss sees ADMIN_COMMANDS in their own chat."""
from __future__ import annotations

NAME = "Pochi 💕"

# The profile's words and the friends' "/" menu are in Pochi's voice file (text/pochi.py: BOT_SHORT_DESCRIPTION,
# BOT_DESCRIPTION, MENU_COMMANDS), so they follow the boss's language. The boss's extra commands stay English.
BOSS_COMMANDS = [   # the rest of the boss's are in /help → 👑 Boss
    ("users", "who can use me 👥"),
    ("update", "get the newest me 🔄"),
    ("cookies", "update site logins 🍪"),
    ("seedr", "torrents through Seedr 🏴‍☠️"),
    ("opensubs", "subtitles from OpenSubtitles 💬"),
    ("discord", "fix link previews on Discord 🎮"),
    ("backup", "save a copy of my data 🗄️"),
]


def _pochi(name: str):
    from ..text import messages as M
    with M.speaking("pochi"):
        return getattr(M, name)


def __getattr__(name: str):
    """SHORT_DESCRIPTION, DESCRIPTION, USER_COMMANDS, ADMIN_COMMANDS: read now, in the boss's language."""
    if name == "SHORT_DESCRIPTION":
        return _pochi("BOT_SHORT_DESCRIPTION")
    if name == "DESCRIPTION":
        return _pochi("BOT_DESCRIPTION")
    if name == "USER_COMMANDS":
        return list(_pochi("MENU_COMMANDS"))
    if name == "ADMIN_COMMANDS":
        return list(_pochi("MENU_COMMANDS")) + BOSS_COMMANDS
    raise AttributeError(name)
