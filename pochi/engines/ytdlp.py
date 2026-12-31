"""yt-dlp: command building and running."""
from __future__ import annotations

import importlib.util
import logging
import re
from functools import lru_cache
from pathlib import Path

from ..browsers import ua_for_cookies
from ..core.errors import TooLarge, human_size
from ..core.progress import parse_ytdlp_progress
from ..text import messages as M
from .common import EngineOutput, finish
from .runner import Runner, RunResult

log = logging.getLogger(__name__)

FORMAT_SORT = "vcodec:h264,res:1080,acodec:m4a"


def fit_selector(fit_bytes: int, cap_bytes: int | None = None) -> str:
    """Best quality whose (known or approximate) size fits; with big files, then the best under the cap;
    otherwise plain best (compressed later)."""
    def lim(n: float) -> str:
        n = int(n)
        return f"[filesize<?{n}][filesize_approx<?{n}]"

    def tier(n: int) -> str:
        return f"bv*{lim(n * 0.85)}+ba{lim(n * 0.12)}/b{lim(n * 0.97)}"
    tiers = [tier(fit_bytes)] + ([tier(cap_bytes)] if cap_bytes and cap_bytes > fit_bytes else [])
    return "/".join(tiers) + "/bv*+ba/b"


@lru_cache(maxsize=1)
def impersonation_available() -> bool:
    """yt-dlp can only look like a real browser (--impersonate) when curl_cffi is installed."""
    return importlib.util.find_spec("curl_cffi") is not None


def build_command(url: str, outdir: Path, *, cookies: Path | None = None, max_bytes: int | None = None,
                  fit_bytes: int | None = None, impersonate: str | None = None,
                  cap_bytes: int | None = None, headers: dict | None = None, quick: bool = False) -> list[str]:
    cmd = ["yt-dlp", "--no-playlist", "--no-progress", "--newline", "--no-mtime", "--playlist-end", "10",
           "-S", FORMAT_SORT, "--merge-output-format", "mp4", "--write-info-json",
           "-o", f"{outdir}/%(id).80s.%(ext)s"]
    if fit_bytes:
        cmd += ["-f", fit_selector(fit_bytes, cap_bytes)]
    if max_bytes:
        cmd += ["--max-filesize", str(max_bytes)]  # skip the download when the size is known to be too big
    if cookies is not None:
        cmd += ["--cookies", str(cookies)]
    for key, value in (headers or {}).items():   # e.g. Referer: some video hosts only answer their own page
        cmd += ["--add-headers", f"{key}:{value}"]
    if impersonate:
        cmd += ["--impersonate", impersonate]
    elif (ua := ua_for_cookies(cookies)) is not None:   # 🍪 look like the browser the cookies came from
        cmd += ["--add-headers", f"User-Agent:{ua}"]
    if quick:   # ⏱️ sites that stall or limit us (Reddit): give up fast, Pochi decides what's next
        cmd += ["--retries", "1", "--extractor-retries", "1", "--socket-timeout", "15"]
    cmd += ["--", url]
    return cmd


def check_skipped_for_size(result: RunResult, max_bytes: int | None) -> None:
    if max_bytes and "larger than max-filesize" in result.text.lower():
        m = re.search(r"\((\d+) bytes >", result.text)
        size = int(m.group(1)) if m else max_bytes + 1
        raise TooLarge(size, message=M.TOO_BIG_TO_DOWNLOAD.format(size=human_size(max_bytes)))


async def download(runner: Runner, url: str, outdir: Path, *, cookies: Path | None = None,
                   timeout: float = 600, max_bytes: int | None = None,
                   fit_bytes: int | None = None, impersonate: str | None = None, on_progress=None,
                   cap_bytes: int | None = None, headers: dict | None = None, quick: bool = False) -> EngineOutput:
    result = await _run(runner, url, outdir, cookies=cookies, timeout=timeout, max_bytes=max_bytes,
                        fit_bytes=fit_bytes, impersonate=impersonate, on_progress=on_progress,
                        cap_bytes=cap_bytes, headers=headers, quick=quick)
    if result.returncode != 0 and not impersonate and looks_blocked(result.stderr) and impersonation_available():
        log.info("site blocked yt-dlp; trying once more as Chrome")
        outdir = outdir / "chrome"   # 🕵️ a site that turns away non-browsers: one more try looking like Chrome
        result = await _run(runner, url, outdir, cookies=cookies, timeout=timeout, max_bytes=max_bytes,
                            fit_bytes=fit_bytes, impersonate="chrome", on_progress=on_progress,
                            cap_bytes=cap_bytes, headers=headers, quick=quick)
    check_skipped_for_size(result, max_bytes)
    return finish("yt-dlp", result, outdir)


_BLOCKED = ("http error 403", "forbidden", "cloudflare", "impersonat", "anti-bot", "captcha")


def looks_blocked(stderr: str) -> bool:
    """The site turned yt-dlp away for not being a browser (not 'too many requests', not 'gone')."""
    t = (stderr or "").lower()
    return any(s in t for s in _BLOCKED) and "429" not in t


async def _run(runner: Runner, url: str, outdir: Path, *, cookies, timeout, max_bytes, fit_bytes, impersonate,
               on_progress, cap_bytes, headers, quick):
    outdir.mkdir(parents=True, exist_ok=True)
    cmd = build_command(url, outdir, cookies=cookies, max_bytes=max_bytes, fit_bytes=fit_bytes,
                        impersonate=impersonate, cap_bytes=cap_bytes, headers=headers, quick=quick)
    if on_progress is None:
        result = await runner.run(cmd, timeout=timeout, stage="download")
    else:
        async def on_line(line: str) -> None:
            pct = parse_ytdlp_progress(line)
            if pct is not None:
                await on_progress(pct)
        result = await runner.run(cmd, timeout=timeout, stage="download", on_output=on_line)
    return result
