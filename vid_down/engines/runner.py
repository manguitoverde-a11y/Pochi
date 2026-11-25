"""Run external tools as async subprocesses with hard, killable timeouts."""
from __future__ import annotations

import asyncio
import logging
import os
import signal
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
                  cwd: Path | None = None) -> RunResult: ...


def _kill_group(proc: asyncio.subprocess.Process) -> None:
    try:
        os.killpg(proc.pid, signal.SIGKILL)
    except (ProcessLookupError, PermissionError):
        pass


class SubprocessRunner:
    async def run(self, argv: list[str], *, timeout: float, stage: str,
                  cwd: Path | None = None) -> RunResult:
        log.debug("run [%s] %s", stage, " ".join(map(str, argv)))
        try:
            proc = await asyncio.create_subprocess_exec(
                *map(str, argv), cwd=cwd, stdin=asyncio.subprocess.DEVNULL,
                stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE,
                start_new_session=True)
        except FileNotFoundError:
            raise ToolFailed(str(argv[0]), "binary not found") from None
        try:
            out, err = await asyncio.wait_for(proc.communicate(), timeout=timeout)
        except asyncio.TimeoutError:
            _kill_group(proc)
            await proc.wait()
            log.warning("timeout after %ss in stage %s: %s", timeout, stage, argv[0])
            raise TimedOut(stage) from None
        except asyncio.CancelledError:
            _kill_group(proc)
            await proc.wait()
            raise
        return RunResult(proc.returncode or 0, out.decode(errors="replace"), err.decode(errors="replace"))
