"""Captions with v1's exact labels and emojis, safe for Telegram MarkdownV2 (inline-code spans).
Every dynamic field is cut to 43 characters so a caption never spills onto a third or fourth line."""
from __future__ import annotations

import re

# v1 labels, verbatim
YOUTUBE = "🔴 YouTube"
INSTAGRAM = "📸 Instagram"
INSTAGRAM_STORY = "📸 Instagram Story"
X = "✖ Post from"
TIKTOK = "📲 TikTok"
REDDIT = "🟧 Reddit"
FACEBOOK = "🟦 Facebook post by"
EROME = "💗 Erome"
TWITCH = "Twitch Clip by"
GENERIC = "❔"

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


def code_span(text: str) -> str:
    return ("`" + escape_code(text) + "`")[:MAX_CAPTION]


def reddit_caption(subreddit: str | None, title: str | None) -> str:
    """v1: `🟧 Reddit | sub` and `✉ title` as two separate spans."""
    first = REDDIT + (f" | {clip(subreddit)}" if clip(subreddit) else "")
    t = clip(title)
    return code_span(first) + (f"\n{code_span('✉ ' + t)}" if t else "")


def chan_caption(filename: str, board: str | None, thread: str | None = None) -> str:
    """v1: `<original file name, 35 chars> \n✉:From <board> - <thread title>`."""
    text = f"{filename[:35]} "
    if board:
        text += f"\n✉:From {board}"
        if clip(thread):
            text += f" - {clip(thread)}"
    return code_span(text)
