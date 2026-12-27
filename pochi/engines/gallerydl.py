"""gallery-dl: command building and running."""
from __future__ import annotations

from pathlib import Path

from ..browsers import ua_for_cookies
from .common import EngineOutput, collect_output, finish
from .runner import Runner, RunResult

FILENAME = "{category}_{id}_{num:>02}.{extension}"


def build_command(url: str, outdir: Path, *, cookies: Path | None = None, user_agent: str | None = None,
                  sleep_request: str | None = None, extra: list[str] | None = None, retries: int = 2) -> list[str]:
    cmd = ["gallery-dl", "-D", str(outdir), "-o", "directory=", "-f", FILENAME, "--write-metadata",
           "--retries", str(retries)]
    if cookies is not None:
        cmd += ["--cookies", str(cookies), "-o", "cookies-update=true"]
    user_agent = user_agent or ua_for_cookies(cookies)   # 🍪 look like the browser the cookies came from
    if user_agent:
        cmd += ["-o", f"extractor.user-agent={user_agent}"]
    if sleep_request:
        cmd += ["--sleep-request", sleep_request]
    cmd += list(extra or [])
    cmd += ["--", url]
    return cmd


async def run_raw(runner: Runner, url: str, outdir: Path, *, cookies: Path | None = None,
                  user_agent: str | None = None, sleep_request: str | None = None,
                  timeout: float = 600, extra: list[str] | None = None, retries: int = 2) -> RunResult:
    outdir.mkdir(parents=True, exist_ok=True)
    cmd = build_command(url, outdir, cookies=cookies, user_agent=user_agent, sleep_request=sleep_request,
                        extra=extra, retries=retries)
    return await runner.run(cmd, timeout=timeout, stage="download")


def result_to_output(result: RunResult, outdir: Path) -> EngineOutput:
    # gallery-dl exits non-zero when *some* files failed; keep what arrived if anything did.
    if result.returncode != 0 and collect_output(outdir)[0]:
        files, info = collect_output(outdir)
        return EngineOutput(files, info, result.stderr)
    return finish("gallery-dl", result, outdir)


async def download(runner: Runner, url: str, outdir: Path, *, cookies: Path | None = None,
                   user_agent: str | None = None, sleep_request: str | None = None,
                   timeout: float = 600, extra: list[str] | None = None) -> EngineOutput:
    result = await run_raw(runner, url, outdir, cookies=cookies, user_agent=user_agent,
                           sleep_request=sleep_request, timeout=timeout, extra=extra)
    return result_to_output(result, outdir)
