"""🛡️ Discord scam guard (no discord.py here): fake Discord/Steam/Nitro sites, bait messages, and the
copy-paste spam that hacked accounts send to every channel at once."""
from __future__ import annotations

import re
import time
import unicodedata
from collections import defaultdict, deque
from urllib.parse import urlsplit

from .modlog import defang

OFFICIAL = ("discord.com", "discord.gg", "discordapp.com", "discordapp.net", "discord.gift", "discord.media",
            "discord.new", "discordstatus.com", "discord.dev", "steampowered.com", "steamcommunity.com",
            "steamstatic.com", "steamchina.com", "steamdeck.com")
BRANDS = ("discord", "discordapp", "steamcommunity", "steampowered", "discordnitro")
_TWO_PART_TLDS = {"co", "com", "net", "org", "gov", "edu", "ac"}
_LINK = re.compile(r"https?://[^\s<>|]+", re.I)
_LOOKALIKE = str.maketrans({"0": "o", "1": "i", "l": "i", "|": "i", "!": "i", "3": "e", "4": "a", "5": "s",
                            "7": "t", "@": "a", "$": "s",
                            "а": "a", "е": "e", "о": "o", "р": "p", "с": "c", "ѕ": "s", "і": "i", "ј": "j",
                            "ԁ": "d", "ɡ": "g", "ⅰ": "i"})
_BAIT = re.compile(r"free\s*nitro|nitro\s*(?:for\s*)?free|\bnitro\s*gift|gift(?:ing)?\s*nitro|steam\s*gift|"
                   r"\$\s*\d+\s*(?:steam|gift)|\d+\s*\$\s*(?:steam|gift)|airdrop|claim\s*your\s*(?:nitro|gift)",
                   re.I)
SPAM_WINDOW_S = 60
SPAM_CHANNELS = 3
KEEP_S = 600


def _host(url: str) -> str:
    host = (urlsplit(url).hostname or "").lower().rstrip(".")
    if "xn--" in host:
        try:
            host = host.encode().decode("idna")
        except UnicodeError:
            pass
    return host


def _official(host: str) -> bool:
    return any(host == d or host.endswith("." + d) for d in OFFICIAL)


def _name(host: str) -> str:
    """The part of a domain someone registered: 'dlscord-gift' for 'www.dlscord-gift.com'."""
    labels = host.split(".")
    if len(labels) >= 3 and labels[-2] in _TWO_PART_TLDS:
        return labels[-3]
    return labels[-2] if len(labels) >= 2 else host


def _plain(text: str) -> str:
    text = unicodedata.normalize("NFKC", text).lower().translate(_LOOKALIKE)
    return re.sub(r"[^a-z]", "", text)


SAFE = ("discord.me",)   # well-known sites named exactly like the brand
_SCAM_WORDS = ("gift", "nitro", "free", "promo", "claim", "airdrop", "drop", "reward", "giveaway", "trade", "bonus")


def _typo(a: str, b: str) -> bool:
    """One letter off, a swap counting as one (discrod, steamcommunlty). Discogs is two off: fine."""
    if a == b or abs(len(a) - len(b)) > 1:
        return False
    d = [[0] * (len(b) + 1) for _ in range(len(a) + 1)]
    for i in range(len(a) + 1):
        d[i][0] = i
    for j in range(len(b) + 1):
        d[0][j] = j
    for i in range(1, len(a) + 1):
        for j in range(1, len(b) + 1):
            d[i][j] = min(d[i - 1][j] + 1, d[i][j - 1] + 1, d[i - 1][j - 1] + (a[i - 1] != b[j - 1]))
            if i > 1 and j > 1 and a[i - 1] == b[j - 2] and a[i - 2] == b[j - 1]:
                d[i][j] = min(d[i][j], d[i - 2][j - 2] + 1)
    return d[-1][-1] <= 1


def fake_site(host: str) -> bool:
    if not host or _official(host) or any(host == d or host.endswith("." + d) for d in SAFE):
        return False
    raw = re.sub(r"[^a-z]", "", unicodedata.normalize("NFKC", _name(host)).lower())
    name = _plain(_name(host))
    whole = _plain(host)
    for brand in BRANDS:
        if name == brand:
            return True                              # discordapp.gifts, discord.xyz
        if brand in name and brand not in raw:
            return True                              # look-alike letters: dlscord-gift, d1scord, dіscord
        if brand in name and any(w in whole.replace(brand, "") for w in _SCAM_WORDS):
            return True                              # discord-nitro, steamcommunity-gift
        if brand not in name and _typo(name, brand):
            return True                              # discrod.com, steamcommunlty.ru
    return "nitro" in name and any(w in whole for w in ("gift", "free", "claim"))   # nitro-gift-free.xyz


def check(text: str) -> str | None:
    """Why a message looks like a scam, or None. The site is named so it can't be clicked."""
    links = [m.group(0) for m in _LINK.finditer(text or "")]
    if not links:
        return None
    hosts = [_host(u) for u in links]
    for host in hosts:
        if fake_site(host):
            return f"fake site {defang(host)}"
    if _BAIT.search(text) and any(not _official(h) for h in hosts):
        return "scam bait with a link"
    return None


def _same(text: str) -> str:
    return " ".join((text or "").lower().split())


class SpamTracker:
    """Recent messages with links, per person: the same one in 3 channels within a minute is a hacked
    account. Also finds the copies to delete. Memory only, last 10 minutes."""

    def __init__(self):
        self._recent: dict[int, deque] = defaultdict(deque)   # user -> (when, channel, message, text)

    def _trim(self, user: int, now: float) -> deque:
        q = self._recent[user]
        while q and now - q[0][0] > KEEP_S:
            q.popleft()
        return q

    def add(self, user: int, channel: int, message: int, text: str, when: float | None = None) -> list:
        """Remember a message; returns [(channel, message)] of its copies when it's spam, else []."""
        now = time.monotonic() if when is None else when
        q = self._trim(user, now)
        if not _LINK.search(text or "") and "@everyone" not in (text or ""):
            return []
        key = _same(text)
        q.append((now, channel, message, key))
        recent = [(c, m) for t, c, m, k in q if k == key and now - t <= SPAM_WINDOW_S]
        return recent if len({c for c, _ in recent}) >= SPAM_CHANNELS else []

    def copies(self, user: int, text: str, now: float | None = None) -> list:
        now = time.monotonic() if now is None else now
        key = _same(text)
        return [(c, m) for t, c, m, k in self._trim(user, now) if k == key]
