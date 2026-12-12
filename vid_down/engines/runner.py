"""Run external tools as async subprocesses with hard, killable timeouts."""
from __future__ import annotations

import asyncio
import logging
import os
import shutil
import signal
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

from ..core.errors import TimedOut, ToolFailed

log = logging.getLogger(__name__)


@dataclass
class RunResult:
    returncode: int
    stdout: str
    stderr: str

    def tail(self, n: int = 2000) -> str:
        return self.stderr[-n:]

    @property
    def text(self) -> str:
        return f"{self.stdout}\n{self.stderr}"


class Runner(Protocol):
    async def run(self, argv: list[str], *, timeout: float, stage: str,
                  cwd: Path | None = None, on_output=None) -> RunResult: ...


IS_WINDOWS = os.name == "nt"


def resolve_binary(name: str) -> str:
    """Prefer tools installed next to this Python (the venv), so PATH needn't include the venv."""
    here = os.path.dirname(sys.executable)
    return shutil.which(name, path=here) or shutil.which(name) or name


def _spawn_kwargs() -> dict:
    if IS_WINDOWS:  # own process group so the whole tree can be killed with taskkill /T
        return {"creationflags": getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0x200)}
    return {"start_new_session": True}


def _kill_group(proc) -> None:
    """Kill the process and everything it started (e.g. ffmpeg spawned by yt-dlp)."""
    if IS_WINDOWS:
        try:
            subprocess.run(["taskkill", "/F", "/T", "/PID", str(proc.pid)], stdout=subprocess.DEVNULL,
                           stderr=subprocess.DEVNULL, timeout=10)
        except (OSError, subprocess.SubprocessError):
            pass
        try:
            proc.kill()
        except (ProcessLookupError, OSError):
            pass
        return
    try:
        os.killpg(proc.pid, signal.SIGKILL)
    except (ProcessLookupError, PermissionError):
        pass


async def _pump(stream, buf: list[bytes], on_output) -> None:
    while True:
        try:
            line = await stream.readline()
        except ValueError:            # a single line over the 1 MiB limit: take what's there
            line = await stream.read(1024 * 1024)
        if not line:
            return
        buf.append(line)
        try:
            await on_output(line.decode(errors="replace").rstrip("\r\n"))
        except Exception:
            log.debug("progress callback failed", exc_info=True)


class SubprocessRunner:
    async def run(self, argv: list[str], *, timeout: float, stage: str,
                  cwd: Path | None = None, on_output=None) -> RunResult:
        """on_output: optional async callback(line) called for every stdout/stderr line as it appears."""
        argv = [resolve_binary(str(argv[0])), *map(str, argv[1:])]
        log.debug("run [%s] %s", stage, " ".join(argv))
        try:
            proc = await asyncio.create_subprocess_exec(
                *argv, cwd=cwd, stdin=asyncio.subprocess.DEVNULL,
                stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE, limit=1024 * 1024,
                **_spawn_kwargs())
        except FileNotFoundError:
            raise ToolFailed(str(argv[0]), "binary not found") from None
        try:
            if on_output is None:
                out, err = await asyncio.wait_for(proc.communicate(), timeout=timeout)
            else:
                out_buf: list[bytes] = []
                err_buf: list[bytes] = []
                await asyncio.wait_for(asyncio.gather(_pump(proc.stdout, out_buf, on_output),
                                                      _pump(proc.stderr, err_buf, on_output), proc.wait()),
                                       timeout=timeout)
                out, err = b"".join(out_buf), b"".join(err_buf)
        except asyncio.TimeoutError:
            _kill_group(proc)
            await proc.wait()
            log.warning("timeout after %ss in stage %s: %s", timeout, stage, argv[0])
            raise TimedOut(stage, minutes=timeout / 60) from None
        except asyncio.CancelledError:
            _kill_group(proc)
            await proc.wait()
            raise
        return RunResult(proc.returncode or 0, out.decode(errors="replace"), err.decode(errors="replace"))
