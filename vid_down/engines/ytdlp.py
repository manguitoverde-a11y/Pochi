"""yt-dlp: command building and running."""
from __future__ import annotations

from pathlib import Path

from .common import EngineOutput, finish
from .runner import Runner

FORMAT_SORT = "vcodec:h264,res:1080,acodec:m4a"


def build_command(url: str, outdir: Path, *, cookies: Path | None = None) -> list[str]:
    cmd = ["yt-dlp", "--no-playlist", "--no-progress", "--newline", "--no-mtime", "--playlist-end", "10",
           "-S", FORMAT_SORT, "--merge-output-format", "mp4", "--write-info-json",
           "-o", f"{outdir}/%(id).80s.%(ext)s"]
    if cookies is not None:
        cmd += ["--cookies", str(cookies)]
    cmd += ["--", url]
    return cmd


async def download(runner: Runner, url: str, outdir: Path, *, cookies: Path | None = None,
                   timeout: float = 600) -> EngineOutput:
    outdir.mkdir(parents=True, exist_ok=True)
    result = await runner.run(build_command(url, outdir, cookies=cookies), timeout=timeout, stage="download")
    return finish("yt-dlp", result, outdir)
