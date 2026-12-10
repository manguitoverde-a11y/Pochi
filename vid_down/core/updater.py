"""/update: pull the latest code from GitHub, refresh yt-dlp/gallery-dl, and say whether a restart is needed.

Only fast-forwards (never merges or overwrites). If someone edited files on the Pi, it stops and says which.
Runs through the same runner as downloads, so tests can fake every command."""
from __future__ import annotations

import logging
from dataclasses import dataclass, field
from pathlib import Path

log = logging.getLogger(__name__)
TOOLS = ["yt-dlp", "gallery-dl"]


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
            return UpdateResult(False, "Couldn't reach GitHub. Check the Pi's internet and its deploy key.")
        dirty = [line[3:] for line in (await git("status", "--porcelain", "--untracked-files=no")).stdout.splitlines()
                 if line.strip()]
        if dirty:
            return UpdateResult(False, "Files were changed on the Pi, so I didn't touch anything: "
                                       + ", ".join(dirty) + ". Undo them with: git -C ~/vid-down checkout .")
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
        lines += [f"• {c}" for c in r.commits[:shown]]
        if n > shown:
            lines.append(f"…and {n - shown} more")
    if r.tools_updated:
        lines.append("🔧 yt-dlp / gallery-dl updated.")
    lines.append("🔄 Restarting… I'll be back in about 15 seconds.")
    return "\n".join(lines)
