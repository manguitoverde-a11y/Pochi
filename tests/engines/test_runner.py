import os
import time

import anyio
import pytest

from vid_down.core.errors import TimedOut, ToolFailed
from vid_down.engines.runner import RunResult, SubprocessRunner


@pytest.mark.anyio
async def test_run_ok():
    r = await SubprocessRunner().run(["sh", "-c", "echo hi; echo err >&2; exit 3"], timeout=5, stage="t")
    assert (r.returncode, r.stdout.strip(), r.stderr.strip()) == (3, "hi", "err")


@pytest.mark.anyio
async def test_timeout_kills_children(tmp_path):
    pidfile = tmp_path / "child.pid"
    argv = ["sh", "-c", f"sleep 30 & echo $! > {pidfile}; wait"]
    t0 = time.monotonic()
    with pytest.raises(TimedOut):
        await SubprocessRunner().run(argv, timeout=0.5, stage="engine")
    assert time.monotonic() - t0 < 5
    child = int(pidfile.read_text())
    await anyio.sleep(0.2)
    assert not _alive(child)


def _alive(pid):
    try:
        with open(f"/proc/{pid}/stat") as f:
            return f.read().split(")")[-1].split()[0] != "Z"  # zombie = dead, awaiting reap
    except FileNotFoundError:
        return False


@pytest.mark.anyio
async def test_missing_binary():
    with pytest.raises(ToolFailed):
        await SubprocessRunner().run(["no-such-binary-xyz"], timeout=5, stage="t")


@pytest.mark.anyio
async def test_event_loop_not_blocked():
    ticks = 0

    async def ticker():
        nonlocal ticks
        for _ in range(8):
            await anyio.sleep(0.1)
            ticks += 1

    async with anyio.create_task_group() as tg:
        tg.start_soon(ticker)
        await SubprocessRunner().run(["sleep", "1"], timeout=5, stage="t")
    assert ticks >= 5


def test_tail():
    assert RunResult(1, "", "x" * 10 + "END").tail(3) == "END"


def test_tools_found_next_to_python_even_off_path(tmp_path, monkeypatch):
    from vid_down.engines import runner as r
    bindir = tmp_path / "venv-bin"
    bindir.mkdir()
    tool = bindir / "yt-dlp"
    tool.write_text("#!/bin/sh\necho ok\n")
    tool.chmod(0o755)
    monkeypatch.setattr(r.sys, "executable", str(bindir / "python"))
    monkeypatch.setenv("PATH", "/nonexistent")
    assert r.resolve_binary("yt-dlp") == str(tool)
    assert r.resolve_binary("no-such-tool-xyz") == "no-such-tool-xyz"


@pytest.mark.anyio
async def test_venv_tool_runs_without_path(tmp_path, monkeypatch):
    from vid_down.engines import runner as r
    bindir = tmp_path / "bin"
    bindir.mkdir()
    tool = bindir / "fake-tool"
    tool.write_text("#!/bin/sh\necho from-venv\n")
    tool.chmod(0o755)
    monkeypatch.setattr(r.sys, "executable", str(bindir / "python"))
    monkeypatch.setenv("PATH", "/usr/bin:/bin")
    res = await SubprocessRunner().run(["fake-tool"], timeout=5, stage="t")
    assert res.stdout.strip() == "from-venv"


def test_windows_kills_whole_tree_with_taskkill(monkeypatch):
    from vid_down.engines import runner as r
    calls = []
    monkeypatch.setattr(r, "IS_WINDOWS", True)
    monkeypatch.setattr(r.subprocess, "run", lambda argv, **kw: calls.append(argv))

    class P:
        pid = 4321

        def kill(self):
            calls.append("kill")
    r._kill_group(P())
    assert calls[0] == ["taskkill", "/F", "/T", "/PID", "4321"]


def test_windows_spawn_kwargs(monkeypatch):
    from vid_down.engines import runner as r
    monkeypatch.setattr(r, "IS_WINDOWS", True)
    kw = r._spawn_kwargs()
    assert "start_new_session" not in kw and "creationflags" in kw
    monkeypatch.setattr(r, "IS_WINDOWS", False)
    assert r._spawn_kwargs() == {"start_new_session": True}
