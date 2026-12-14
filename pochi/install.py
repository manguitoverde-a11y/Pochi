"""The installer's config step (install.sh runs: .venv/bin/python -m pochi.install CONFIG_PATH).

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

REQUIRED = ("BOT_TOKEN", "POCHI_ADMIN_ID")
PLACEHOLDERS = {"123456:replace-me", "111111111"}
ORDER = ("BOT_TOKEN", "POCHI_ADMIN_ID", "POCHI_ALLOWED_USER_IDS", "POCHI_IG_USER_AGENT",
         "POCHI_DATA_DIR", "POCHI_OVERFLOW_DIR", "TELEGRAM_API_ID", "TELEGRAM_API_HASH")
QUESTIONS = {
    "BOT_TOKEN": ("Bot token", "In Telegram, open @BotFather, pick your bot → API Token. Looks like 123456789:AAH..."),
    "POCHI_ADMIN_ID": ("Your Telegram ID (you'll be the boss)",
                          "In Telegram, message @userinfobot and it replies with your ID (just numbers)."),
}
BIG_INTRO = ("\n🚀 Big files (optional): lets Pochi send videos up to 1.5 GB instead of 50 MB.\n"
             "  You turn it on later in Telegram (👑 Boss settings → 🚀). It needs two numbers from Telegram:\n"
             "  1. Open my.telegram.org on your phone or computer and log in with your phone number\n"
             "  2. Tap API development tools (any app name works) and copy api_id and api_hash\n"
             "  You can also skip this and paste them in Telegram later.")
BIG_QUESTIONS = {
    "TELEGRAM_API_ID": ("api_id (press Enter to skip)", "Just numbers, like 1234567."),
    "TELEGRAM_API_HASH": ("api_hash", "32 letters and numbers, like a1b2c3d4…"),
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
            out[key.replace("VID_DOWN_", "POCHI_", 1) if key.startswith("VID_DOWN_") else key] = value
    return out


def missing(answers: dict[str, str]) -> list[str]:
    return [k for k in REQUIRED if not answers.get(k) or answers[k] in PLACEHOLDERS]


def check(key: str, value: str) -> str | None:
    """None if it looks right, else what's wrong (in plain words)."""
    if key == "BOT_TOKEN" and not re.fullmatch(r"\d{5,}:[\w-]{10,}", value):
        return "That doesn't look like a bot token (numbers, a colon, then a long code)."
    if key == "POCHI_ADMIN_ID" and not value.isdigit():
        return "Your Telegram ID is just numbers (not your @username)."
    if key == "TELEGRAM_API_ID" and not re.fullmatch(r"\d{5,12}", value):
        return "api_id is just numbers, like 1234567."
    if key == "TELEGRAM_API_HASH" and not re.fullmatch(r"[0-9a-fA-F]{32}", value):
        return "api_hash is 32 letters and numbers (copy it exactly)."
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
    path = Path(argv[1]).expanduser() if len(argv) > 1 else Path("~/.config/pochi/pochi.env").expanduser()
    answers: dict[str, str] = {}
    if path.exists():
        answers = parse_answers(path.read_text(encoding="utf-8"))
        backup = path.with_name(f"{path.name}.before-install-{time.strftime('%Y%m%d-%H%M%S')}")
        shutil.copy2(path, backup)
        backup.chmod(0o600)   # it has the bot token in it
        print(f"Kept your token, ID and friends from the old config (a copy is at {backup}).")
    for key in missing(answers):
        answers[key] = ask(key, *QUESTIONS[key], required=True)
    if "POCHI_IG_USER_AGENT" not in answers:
        answers["POCHI_IG_USER_AGENT"] = ask("POCHI_IG_USER_AGENT", *UA_QUESTION, required=False)
    if "TELEGRAM_API_ID" not in answers or "TELEGRAM_API_HASH" not in answers:
        print(BIG_INTRO)
        api_id = ask("TELEGRAM_API_ID", *BIG_QUESTIONS["TELEGRAM_API_ID"], required=False)
        if api_id:
            answers["TELEGRAM_API_ID"] = api_id
            answers["TELEGRAM_API_HASH"] = ask("TELEGRAM_API_HASH", *BIG_QUESTIONS["TELEGRAM_API_HASH"],
                                               required=True).lower()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(build_config(answers), encoding="utf-8")
    path.chmod(0o600)
    read_env_file(path)   # make sure it reads back
    print(f"Config saved: {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
