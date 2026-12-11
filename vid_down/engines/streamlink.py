"""/live: record a few minutes of a live stream (Twitch, YouTube live, Kick, ...) with streamlink."""
from __future__ import annotations

from pathlib import Path
from urllib.parse import urlparse

from ..core.errors import InvalidInput, ToolFailed, Unsupported
from ..text import messages as M
from .runner import resolve_binary

QUALITY = "720p,720p60,480p,best"   # 720p usually lands under 50 MB for 3:30; bigger gets squished after
MAX_SECONDS = 210                   # 3:30
STARTUP_S = 120                     # finding the stream, ads, the last segment


def live_argv(exe: str, url: str, out: Path, seconds: int) -> list[str]:
    return [exe, "--stream-segmented-duration", str(int(seconds)), "--force", "-o", str(out), url, QUALITY]


async def record_live(runner, url: str, workdir: Path, seconds: int) -> Path:
    out = workdir / "live.ts"
    r = await runner.run(live_argv(resolve_binary("streamlink"), url, out, seconds),
                         timeout=seconds + STARTUP_S, stage="downloading", cwd=workdir)
    err = (r.stderr or "") + (r.stdout or "")
    if "No plugin can handle URL" in err:
        raise Unsupported("streamlink: no plugin")
    if "No playable streams found" in err:
        raise InvalidInput(M.NOT_LIVE)
    if r.returncode != 0:
        raise ToolFailed("streamlink", r.tail())
    if not out.exists() or out.stat().st_size == 0:
        raise InvalidInput(M.NOT_LIVE)
    return out


_HOSTS = {"twitch.tv": "Twitch", "youtube.com": "YouTube", "youtu.be": "YouTube", "kick.com": "Kick",
          "tiktok.com": "TikTok", "facebook.com": "Facebook", "x.com": "X", "twitter.com": "X"}


def live_caption(url: str) -> str:
    """'🔴 Twitch live' - short, and without the link."""
    host = (urlparse(url).hostname or "").lower().removeprefix("www.").removeprefix("m.")
    name = next((v for k, v in _HOSTS.items() if host == k or host.endswith("." + k)), None)
    return f"🔴 {name} live" if name else "🔴 Live"
