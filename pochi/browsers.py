"""🍪 Which browser the cookies came from, and that browser's current "name" (user agent).

Sites get suspicious when the cookies say one browser and the requests look like another. The boss picks
the browser once (a button after /cookies); the version is worked out from the date, so it stays current."""
from __future__ import annotations

import contextlib
import datetime as dt
import os
from pathlib import Path

KEYS = ("chrome", "edge", "firefox", "safari", "android", "iphone")
LABELS = {"chrome": "💻 Chrome", "edge": "💻 Edge", "firefox": "🦊 Firefox", "safari": "🍎 Safari (Mac)",
          "android": "📱 Android", "iphone": "📱 iPhone"}
NAMES = {"chrome": "Chrome on a computer", "edge": "Edge on a computer", "firefox": "Firefox on a computer",
         "safari": "Safari on a Mac", "android": "Chrome on an Android phone", "iphone": "Safari on an iPhone"}

# Release rhythm: Chrome 160 reached everyone around 2026-12-16, a new one every 2 weeks; Firefox 146 on 2025-12-09, every
# 4 weeks; Safari's big version each September (26 in 2025).
_CHROME = (dt.date(2026, 12, 16), 160, 14)
_FIREFOX = (dt.date(2025, 12, 9), 146, 28)
_DESKTOP = "Windows NT 10.0; Win64; x64"


def _version(anchor, today: dt.date) -> int:
    day, number, every = anchor
    return number + max(0, (today - day).days) // every


def _safari(today: dt.date) -> int:
    return 26 + (today.year - 2025) - (1 if (today.month, today.day) < (9, 15) else 0)


def user_agent(key: str, today: dt.date | None = None) -> str:
    today = today or dt.date.today()
    c, f, s = _version(_CHROME, today), _version(_FIREFOX, today), _safari(today)
    webkit = "AppleWebKit/537.36 (KHTML, like Gecko)"
    return {
        "chrome": f"Mozilla/5.0 ({_DESKTOP}) {webkit} Chrome/{c}.0.0.0 Safari/537.36",
        "edge": f"Mozilla/5.0 ({_DESKTOP}) {webkit} Chrome/{c}.0.0.0 Safari/537.36 Edg/{c}.0.0.0",
        "firefox": f"Mozilla/5.0 ({_DESKTOP}; rv:{f}.0) Gecko/20100101 Firefox/{f}.0",
        "safari": (f"Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) "
                   f"Version/{s}.0 Safari/605.1.15"),
        "android": f"Mozilla/5.0 (Linux; Android 10; K) {webkit} Chrome/{c}.0.0.0 Mobile Safari/537.36",
        "iphone": (f"Mozilla/5.0 (iPhone; CPU iPhone OS 18_6 like Mac OS X) AppleWebKit/605.1.15 "
                   f"(KHTML, like Gecko) Version/{s}.0 Mobile/15E148 Safari/604.1"),
    }[key]


def choice_path(cookies: Path) -> Path:
    """instagram.cookies.txt -> instagram.browser (same folder)."""
    return cookies.with_name(cookies.name.split(".")[0] + ".browser")


def save_choice(cookies: Path, key: str) -> None:
    if key not in KEYS:
        raise ValueError(key)
    path = choice_path(cookies)
    path.write_text(key + "\n")
    os.chmod(path, 0o600)


def forget(cookies: Path) -> None:
    choice_path(cookies).unlink(missing_ok=True)


def chosen(cookies: Path | None) -> str | None:
    if cookies is None:
        return None
    with contextlib.suppress(OSError):
        key = choice_path(cookies).read_text().strip()
        return key if key in KEYS else None
    return None


def ua_for_cookies(cookies: Path | None) -> str | None:
    key = chosen(cookies)
    return user_agent(key) if key else None


def question(site: str, name: str) -> tuple[str, list]:
    """Asked right after new cookies arrive (unanswered: Pochi keeps her usual browser name)."""
    text = f"🍪 Where did these {name} cookies come from? I'll look like that browser, so {name} stays calm."
    keys = [[k for k in KEYS[i:i + 2]] for i in range(0, len(KEYS), 2)]
    return text, [[(LABELS[k], f"ckb:{site}:{k}") for k in row] for row in keys]


def parse_button(data: str) -> tuple[str, str] | None:
    parts = (data or "").split(":")
    if len(parts) != 3 or parts[0] != "ckb" or parts[2] not in KEYS or not parts[1].isalnum():
        return None
    return parts[1], parts[2]


def chosen_text(name: str, key: str) -> str:
    return f"✅ {name} will look like {NAMES[key]}."
