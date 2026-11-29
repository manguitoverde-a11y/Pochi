"""yt-dlp: command building and running."""
from __future__ import annotations

import re
from pathlib import Path

from ..core.errors import TooLarge
from .common import EngineOutput, finish
from .runner import Runner, RunResult

FORMAT_SORT = "vcodec:h264,res:1080,acodec:m4a"


def build_command(url: str, outdir: Path, *, cookies: Path | None = None,
                  max_bytes: int | None = None) -> list[str]:
    cmd = ["yt-dlp", "--no-playlist", "--no-progress", "--newline", "--no-mtime", "--playlist-end", "10",
           "-S", FORMAT_SORT, "--merge-output-format", "mp4", "--write-info-json",
           "-o", f"{outdir}/%(id).80s.%(ext)s"]
    if max_bytes:
        cmd += ["--max-filesize", str(max_bytes)]  # skip the download when the size is known to be too big
    if cookies is not None:
        cmd += ["--cookies", str(cookies)]
    cmd += ["--", url]
    return cmd


def check_skipped_for_size(result: RunResult, max_bytes: int | None) -> None:
    if max_bytes and "larger than max-filesize" in result.text.lower():
        m = re.search(r"\((\d+) bytes >", result.text)
        raise TooLarge(int(m.group(1)) if m else max_bytes + 1, limit_mb=max_bytes // (1024 * 1024))


async def download(runner: Runner, url: str, outdir: Path, *, cookies: Path | None = None,
                   timeout: float = 600, max_bytes: int | None = None) -> EngineOutput:
    outdir.mkdir(parents=True, exist_ok=True)
    cmd = build_command(url, outdir, cookies=cookies, max_bytes=max_bytes)
    result = await runner.run(cmd, timeout=timeout, stage="download")
    check_skipped_for_size(result, max_bytes)
    return finish("yt-dlp", result, outdir)
