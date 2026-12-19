"""/update: pull the latest code from GitHub, refresh yt-dlp/gallery-dl, and say whether a restart is needed.

Only fast-forwards (never merges or overwrites). If someone edited files on the Pi, it stops and says which.
Runs through the same runner as downloads, so tests can fake every command."""
from __future__ import annotations

import asyncio
import re

import logging
from dataclasses import dataclass, field
from pathlib import Path

from .metrics import clip

log = logging.getLogger(__name__)
TOOLS = ["yt-dlp", "gallery-dl", "streamlink"]   # run fresh for every job, so no restart is needed


@dataclass
class UpdateResult:
    ok: bool
    message: str = ""
    commits: list[str] = field(default_factory=list)
    tools_updated: bool = False

    @property
    def restart(self) -> bool:
        return self.ok and (bool(self.commits) or self.tools_updated)


async def self_update(runner, repo: Path, python: Path, timeout: float = 600) -> UpdateResult:
    if not (repo / ".git").exists():
        return UpdateResult(False, "This copy wasn't installed with git, so it can't update itself. "
                                   "Follow 'Updating from GitHub' in deploy/README.md once.")

    async def git(*args: str):
        return await runner.run(["git", *args], timeout=timeout, stage="update", cwd=repo)

    try:
        old = (await git("rev-parse", "HEAD")).stdout.strip()
        if (await git("fetch", "--quiet", "origin")).returncode != 0:
            return UpdateResult(False, "Couldn't reach GitHub. Check the Pi's internet connection.")
        dirty = [line[3:] for line in (await git("status", "--porcelain", "--untracked-files=no")).stdout.splitlines()
                 if line.strip()]
        if dirty:
            return UpdateResult(False, "Files were changed on the Pi, so I didn't touch anything: "
                                       + ", ".join(dirty) + f". Undo them with: git -C {repo} checkout .")
        new = (await git("rev-parse", "@{u}")).stdout.strip()
        commits: list[str] = []
        if new and new != old:
            log_out = (await git("log", "--format=%h %s", f"{old}..{new}")).stdout
            commits = [line.split(" ", 1)[1] if " " in line else line for line in log_out.splitlines() if line]
            changed = (await git("diff", "--name-only", old, new)).stdout.split()
            if (await git("merge", "--ff-only", new)).returncode != 0:
                return UpdateResult(False, "GitHub's version can't be applied cleanly (fast-forward failed).")
            log.info("Updated code: %d new change(s)", len(commits))
            if "requirements.txt" in changed:
                pip = await runner.run([str(python), "-m", "pip", "install", "--quiet", "-r", "requirements.txt"],
                                       timeout=timeout, stage="update", cwd=repo)
                if pip.returncode != 0:
                    return UpdateResult(False, "New code is in, but installing its packages failed. "
                                               "Run /update again or check the logs.", commits)
        tools = await runner.run([str(python), "-m", "pip", "install", "--upgrade", *TOOLS],
                                 timeout=timeout, stage="update", cwd=repo)
        updated = tools.returncode == 0 and "Successfully installed" in tools.stdout
        if updated:
            log.info("Updated download tools")
        return UpdateResult(True, commits=commits, tools_updated=updated)
    except Exception as e:  # timeouts, git missing, ...
        log.exception("update failed")
        return UpdateResult(False, f"The update stopped unexpectedly ({type(e).__name__}). Check the logs.")


def update_reply(r: UpdateResult, shown: int = 10) -> str:
    """What the admin sees after /update (plain words, no persona)."""
    if not r.ok:
        return f"❌ {r.message}"
    if not r.restart:
        return "✅ Already up to date. Nothing to restart."
    lines = []
    if r.commits:
        n = len(r.commits)
        lines.append(f"⬆️ {n} new change{'s' if n != 1 else ''}:")
        lines += [clip("• " + re.split(r";| \(", c, maxsplit=1)[0]) for c in r.commits[:shown]]
        if n > shown:
            lines.append(f"…and {n - shown} more")
    if r.tools_updated:
        lines.append("🔧 yt-dlp / gallery-dl updated.")
    lines.append("🔄 Restarting… back in ~15 s")
    return "\n".join(lines)


# ---- nightly tool refresh (no restart: each download starts the tools fresh) ----------------------
TOOLS_FROM, TOOLS_UNTIL = (4, 30), (6, 0)   # local time window; skipped while anything is downloading


def upgraded_versions(pip_stdout: str) -> list[str]:
    """'Successfully installed gallery-dl-1.30.2 yt-dlp-2026.12.11' -> ['gallery-dl 1.30.2', 'yt-dlp 2026.12.11']."""
    out = []
    for line in pip_stdout.splitlines():
        if line.startswith("Successfully installed"):
            for pkg in line.split()[2:]:
                name, _, version = pkg.rpartition("-")
                if name in TOOLS:
                    out.append(f"{name} {version}")
    return sorted(out)


async def update_tools(runner, python: Path, timeout: float = 600) -> list[str]:
    try:
        r = await runner.run([str(python), "-m", "pip", "install", "--upgrade", *TOOLS], timeout=timeout,
                             stage="update")
    except Exception:
        log.exception("tool update failed")
        return []
    if r.returncode != 0:
        log.warning("tool update failed: %s", r.tail() if hasattr(r, "tail") else r.stderr[-300:])
        return []
    return upgraded_versions(r.stdout)


def tools_due(now: float, last_day: str | None) -> str | None:
    """Today's date when it's 4:30-6:00 and tonight's check hasn't happened yet; otherwise None."""
    import time as _t
    lt = _t.localtime(now)
    if not (TOOLS_FROM <= (lt.tm_hour, lt.tm_min) < TOOLS_UNTIL):
        return None
    today = _t.strftime("%Y-%m-%d", lt)
    return None if last_day == today else today


async def update_when_idle(queue, update, poll: float = 2.0, max_wait: float = 1800, sleep=None,
                           max_slow: float = 5 * 3600) -> str:
    """/update while downloads run. A long 🔥 burn or 🏴‍☠️ torrent (the slow line) can take an hour: meanwhile
    everyday links keep flowing and only new slow jobs wait. Then nothing new starts, the last quick ones
    finish (seconds), and the update runs. update() returns True when Pochi is about to restart (then she
    stays paused; the line resumes after the restart), False when nothing changed (back to work).
    'gave_up' if something never finished."""
    sleep = sleep or asyncio.sleep
    restarting = False
    queue.hold_slow = True
    try:
        waited = 0.0
        while await queue.running_slow() > 0:
            if waited >= max_slow:
                log.warning("Update cancelled: a slow job was still running after %d h", max_slow // 3600)
                return "gave_up"
            await sleep(poll)
            waited += poll
        queue.paused = True
        waited = 0.0
        while (await queue.counts())[1] > 0:
            if waited >= max_wait:
                log.warning("Update cancelled: a download was still running after %d min", max_wait // 60)
                return "gave_up"
            await sleep(poll)
            waited += poll
        restarting = bool(await update())
        return "updated"
    finally:
        if not restarting:
            queue.paused = False
            queue.hold_slow = False
            queue.wakeup.set()
