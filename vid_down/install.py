"""The installer's config step (install.sh runs: .venv/bin/python -m vid_down.install CONFIG_PATH).

Keeps only what the boss told Pochi before (token, their ID, friends, Instagram user agent, data places),
backs up the old file, asks for anything still missing, and writes a small, clean config. Everything
else uses Pochi's own defaults."""
from __future__ import annotations

import re
import shutil
import sys
import time
from pathlib import Path

from .config import BOSS_KEYS, read_env_file

REQUIRED = ("BOT_TOKEN", "VID_DOWN_ADMIN_ID")
PLACEHOLDERS = {"123456:replace-me", "111111111"}
ORDER = ("BOT_TOKEN", "VID_DOWN_ADMIN_ID", "VID_DOWN_ALLOWED_USER_IDS", "VID_DOWN_IG_USER_AGENT",
         "VID_DOWN_DATA_DIR", "VID_DOWN_OVERFLOW_DIR")
QUESTIONS = {
    "BOT_TOKEN": ("Bot token", "In Telegram, open @BotFather, pick your bot → API Token. Looks like 123456789:AAH..."),
    "VID_DOWN_ADMIN_ID": ("Your Telegram ID (you'll be the boss)",
                          "In Telegram, message @userinfobot and it replies with your ID (just numbers)."),
}
UA_QUESTION = ("Your browser's user agent, for Instagram (press Enter to skip)",
               "On the computer you'll export Instagram cookies from, search \"what is my user agent\" and paste it.")


def parse_answers(text: str) -> dict[str, str]:
    """The boss's answers from an old config (comments and Pochi-managed settings are ignored)."""
    out: dict[str, str] = {}
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key, value = key.strip(), value.strip().strip("\"'")
        if key in BOSS_KEYS and value:
            out[key] = value
    return out


def missing(answers: dict[str, str]) -> list[str]:
    return [k for k in REQUIRED if not answers.get(k) or answers[k] in PLACEHOLDERS]


def check(key: str, value: str) -> str | None:
    """None if it looks right, else what's wrong (in plain words)."""
    if key == "BOT_TOKEN" and not re.fullmatch(r"\d{5,}:[\w-]{10,}", value):
        return "That doesn't look like a bot token (numbers, a colon, then a long code)."
    if key == "VID_DOWN_ADMIN_ID" and not value.isdigit():
        return "Your Telegram ID is just numbers (not your @username)."
    return None


def build_config(answers: dict[str, str]) -> str:
    lines = ["# Pochi's config: only what she can't know herself. Everything else uses her own defaults.",
             "# Written by install.sh. Keep it private (never share it).", ""]
    for key in ORDER:
        value = answers.get(key, "").strip()
        if value:
            lines.append(f"{key}={value}")
    return "\n".join(lines) + "\n"


def ask(key: str, question: str, hint: str, required: bool) -> str:
    print(f"\n{question}\n  ({hint})")
    while True:
        value = input("> ").strip()
        if not value and not required:
            return ""
        problem = check(key, value) if value else "This one is needed."
        if problem is None:
            return value
        print(f"  {problem} Try again.")


def take_install_marker(config_path: Path) -> bool:
    """install.sh leaves 'just-installed' next to the config: True once, so Pochi can say she's set up."""
    marker = Path(config_path).expanduser().with_name("just-installed")
    if not marker.exists():
        return False
    marker.unlink(missing_ok=True)
    return True


def main(argv: list[str]) -> int:
    path = Path(argv[1]).expanduser() if len(argv) > 1 else Path("~/.config/vid-down/vid-down.env").expanduser()
    answers: dict[str, str] = {}
    if path.exists():
        answers = parse_answers(path.read_text(encoding="utf-8"))
        backup = path.with_name(f"{path.name}.before-install-{time.strftime('%Y%m%d-%H%M%S')}")
        shutil.copy2(path, backup)
        backup.chmod(0o600)   # it has the bot token in it
        print(f"Kept your token, ID and friends from the old config (a copy is at {backup}).")
    for key in missing(answers):
        answers[key] = ask(key, *QUESTIONS[key], required=True)
    if "VID_DOWN_IG_USER_AGENT" not in answers:
        answers["VID_DOWN_IG_USER_AGENT"] = ask("VID_DOWN_IG_USER_AGENT", *UA_QUESTION, required=False)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(build_config(answers), encoding="utf-8")
    path.chmod(0o600)
    read_env_file(path)   # make sure it reads back
    print(f"Config saved: {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
