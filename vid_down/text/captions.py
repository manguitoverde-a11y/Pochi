"""Captions in the v1 look, safe for Telegram MarkdownV2 (inline-code span)."""
from __future__ import annotations

import re

YOUTUBE = "🔴 YouTube"
INSTAGRAM = "📸 Instagram"
X = "🐦 X"
TIKTOK = "🎵 TikTok"
REDDIT = "👽 Reddit"
FACEBOOK = "📘 Facebook"
EROME = "🔞 Erome"
CHAN = "🍀 4chan"
TWITCH = "🟣 Twitch clip"
GENERIC = "🔗 Link"
TRIM = "✂️ Trimmed"
CONVERT = "🎞 Converted"

MAX_CAPTION = 1024


def escape_code(text: str) -> str:
    return text.replace("\\", "\\\\").replace("`", "\\`")


def clip(text: str | None, n: int = 43) -> str:
    if not text:
        return ""
    text = re.sub(r"\s+", " ", str(text)).strip()
    text = "".join(c for c in text if c.isprintable())
    return text[: n - 3] + "..." if len(text) > n else text


def build_caption(icon_label: str, who: str | None = None, title: str | None = None) -> str:
    first = escape_code(icon_label)
    w = clip(who)
    if w:
        first += " " + escape_code(w)
    body = first
    t = clip(title)
    if t:
        body += "\n✉: " + escape_code(t)
    return ("`" + body + "`")[:MAX_CAPTION]
