"""Captions, in Telegram HTML:

    🎵 <b>@mangofan</b>                     line 1: who posted it (bold), @handle or a badge in monospace
    <i>pov: your cat hears the fridge…</i>  line 2: the post's text in italics (left out when there is none)

Every field is HTML-escaped and cut short, pieces are joined with " • ", and a missing piece never
leaves a dangling bullet, an empty tag or the word "None". Restyle any platform in PLATFORM_STYLES below."""
from __future__ import annotations

import html
import re
from dataclasses import dataclass
from urllib.parse import urlparse

SEP = " • "
NAME_MAX = 25      # names and @handles
TEXT_MAX = 43      # clip()'s default length
LINE_MAX = 30      # the italic line under the header: one short line on a phone
MAX_CAPTION = 1024


@dataclass(frozen=True)
class Style:
    emoji: str
    label: str           # the platform's name, used when nothing better is known
    lead: str = "name"   # "name": bold creator/channel · "handle": bold @user · "post": bold word + @handle
    word: str = "Post"   # for lead="post": "Post", "Story", "Pin", ...


# ---- edit freely: emoji, name and layout per platform ----------------------------------------------
PLATFORM_STYLES: dict[str, Style] = {
    "youtube": Style("🔴", "YouTube"),
    "tiktok": Style("🎵", "TikTok", "handle"),
    "instagram": Style("📸", "Instagram", "post", "Post"),
    "instagram_story": Style("📸", "Instagram", "post", "Story"),
    "x": Style("✖", "X", "post", "Post"),
    "reddit": Style("🟧", "Reddit"),
    "facebook": Style("🟦", "Facebook"),
    "erome": Style("💗", "Erome", "post", "Erome"),
    "twitch": Style("🟪", "Twitch"),
    "kick": Style("🟩", "Kick"),
    "vimeo": Style("🟦", "Vimeo"),
    "dailymotion": Style("🔵", "Dailymotion"),
    "bluesky": Style("🦋", "Bluesky", "post", "Post"),
    "threads": Style("🧵", "Threads", "post", "Post"),
    "pinterest": Style("📌", "Pinterest", "post", "Pin"),
    "tumblr": Style("✒️", "Tumblr", "post", "Post"),
    "soundcloud": Style("🎧", "SoundCloud"),
    "chan": Style("🍀", "4chan"),
    "other": Style("🛸", ""),   # any other site: its domain in monospace
}

# Web addresses -> platform (subdomains like www., m., old. match too).
DOMAINS: dict[str, str] = {
    "youtube.com": "youtube", "youtu.be": "youtube", "tiktok.com": "tiktok", "instagram.com": "instagram",
    "x.com": "x", "twitter.com": "x", "reddit.com": "reddit", "redd.it": "reddit", "facebook.com": "facebook",
    "fb.watch": "facebook", "erome.com": "erome", "twitch.tv": "twitch", "kick.com": "kick", "vimeo.com": "vimeo",
    "dailymotion.com": "dailymotion", "dai.ly": "dailymotion", "bsky.app": "bluesky", "threads.net": "threads",
    "threads.com": "threads", "pinterest.com": "pinterest", "pin.it": "pinterest", "tumblr.com": "tumblr",
    "soundcloud.com": "soundcloud", "4chan.org": "chan", "4cdn.org": "chan",
}

# Labels the boss added from Telegram (/label example.tv 🎬 ExampleTV), loaded from the database at startup.
_CUSTOM: dict[str, Style] = {}


def set_custom_label(domain: str, emoji: str | None, label: str | None) -> None:
    domain = domain.lower().removeprefix("www.")
    if emoji and label:
        _CUSTOM[domain] = Style(emoji, label)
    else:
        _CUSTOM.pop(domain, None)


def custom_labels() -> dict[str, Style]:
    return dict(_CUSTOM)


def host_of(url: str) -> str:
    return (urlparse(url).hostname or "").lower().removeprefix("www.")


def _match(host: str, table: dict) -> str | None:
    for domain in table:
        if host == domain or host.endswith("." + domain):
            return domain
    return None


def style_for_url(url: str) -> tuple[str, Style]:
    """The platform key and style for a link; unknown sites get the 'other' style."""
    host = host_of(url)
    if (d := _match(host, _CUSTOM)):
        return d, _CUSTOM[d]
    if (d := _match(host, DOMAINS)):
        return DOMAINS[d], PLATFORM_STYLES[DOMAINS[d]]
    return "other", PLATFORM_STYLES["other"]


# ---- building ------------------------------------------------------------------------------------
def clip(text, n: int = TEXT_MAX) -> str:
    if not text:
        return ""
    text = re.sub(r"\s+", " ", str(text)).strip()
    text = "".join(c for c in text if c.isprintable())
    return text[: n - 1] + "…" if len(text) > n else text


_TAG = re.compile(r"^#\w+$")


def line(text) -> str:
    """The post's words as one short line: hashtags at the end dropped, '#' taken off the rest,
    cut at a word with '…' when it's long."""
    words = clip(text, 10_000).split()
    while words and _TAG.match(words[-1]):
        words.pop()
    text = " ".join(w[1:] if _TAG.match(w) else w for w in words)
    if len(text) <= LINE_MAX:
        return text
    cut = text[:LINE_MAX]
    space = cut.rfind(" ")
    cut = cut[:space] if space >= 12 else cut[:LINE_MAX - 1]
    return cut.rstrip(" ,.;:-") + "…"


def _b(s: str) -> str:
    return f"<b>{html.escape(s)}</b>"


def _code(s: str) -> str:
    return f"<code>{html.escape(s)}</code>"


def render(style: Style, *, name=None, handle=None, text=None, badge=None, domain=None) -> str:
    name, handle, text = clip(name, NAME_MAX), clip(handle, NAME_MAX).lstrip("@"), line(text)
    pieces = []
    if domain and not style.label:          # unknown site: its domain
        pieces.append(_code(domain))
    elif style.lead == "handle":
        pieces.append(_b(f"@{handle}" if handle else (name or style.label)))
    elif style.lead == "post":
        pieces.append(_b(style.word if handle else style.label))
        if handle:
            pieces.append(_code(f"@{handle}"))
    else:
        pieces.append(_b(name or style.label))
    if badge:
        pieces.append(_code(badge))
    first = f"{style.emoji} " + SEP.join(p for p in pieces if p)
    return (first + (f"\n<i>{html.escape(text)}</i>" if text else ""))[:MAX_CAPTION]


def caption(platform: str, *, name=None, handle=None, text=None, badge=None) -> str:
    return render(PLATFORM_STYLES.get(platform, PLATFORM_STYLES["other"]),
                  name=name, handle=handle, text=text, badge=badge)


def caption_who(platform: str, who=None, text=None, badge=None) -> str:
    """'who' becomes the bold name or the @handle, whichever that platform's style uses."""
    style = PLATFORM_STYLES.get(platform, PLATFORM_STYLES["other"])
    if style.lead in ("handle", "post"):
        return render(style, handle=who, text=text, badge=badge)
    return render(style, name=who, text=text, badge=badge)


def caption_for_url(url: str, *, who=None, text=None, badge=None) -> str:
    """For sites found by their address: 'who' goes where that platform's style wants it."""
    key, style = style_for_url(url)
    if key == "twitch" and "/videos/" in urlparse(url).path and not badge:
        badge = "VOD"
    if key == "other":
        return render(style, text=text, badge=badge, domain=host_of(url) or "link")
    if style.lead in ("handle", "post"):
        return render(style, handle=who, text=text, badge=badge)
    return render(style, name=who, text=text, badge=badge)


def plain(caption_html: str | None) -> str | None:
    """Fallback when Telegram refuses the formatting: the same words without tags."""
    if caption_html is None:
        return None
    return html.unescape(re.sub(r"</?(b|i|code)>", "", caption_html))


def chan_caption(filename: str, board: str | None, thread: str | None = None) -> str:
    """🍀 /board/ on the first line, the thread title on the second (the server's file name is left out)."""
    return caption("chan", name=f"/{board}/" if board else None, text=thread)
