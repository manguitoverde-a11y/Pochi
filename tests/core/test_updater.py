"""/update: pull the latest code from GitHub, refresh the download tools, then restart."""
from pathlib import Path

import pytest

from vid_down.core.updater import self_update
from vid_down.engines.runner import RunResult

pytestmark = pytest.mark.anyio
PY = Path("/venv/bin/python")


class Git:
    """Fake runner: answers git/pip commands from a script and records them."""

    def __init__(self, **over):
        self.calls = []
        self.answers = {
            "rev-parse HEAD": RunResult(0, "aaa111\n", ""),
            "fetch": RunResult(0, "", ""),
            "status": RunResult(0, "", ""),
            "rev-parse @{u}": RunResult(0, "bbb222\n", ""),
            "log": RunResult(0, "bbb222 Pochi learns to say pwease\nccc333 Fix reddit\n", ""),
            "diff": RunResult(0, "vid_down/text/pochi.py\n", ""),
            "merge": RunResult(0, "", ""),
            "pip tools": RunResult(0, "Requirement already satisfied: yt-dlp\n", ""),
            "pip reqs": RunResult(0, "", ""),
        }
        self.answers.update(over)

    async def run(self, argv, *, timeout, stage, cwd=None, on_output=None):
        self.calls.append(argv)
        if argv[0] == "git":
            key = argv[1] if argv[1] not in ("rev-parse",) else f"rev-parse {argv[-1]}"
        elif "-r" in argv:
            key = "pip reqs"
        else:
            key = "pip tools"
        return self.answers[key]


def ran(g, word):
    return [c for c in g.calls if word in " ".join(c)]


async def test_new_code_is_pulled_listed_and_needs_a_restart(tmp_path):
    (tmp_path / ".git").mkdir()
    g = Git()
    r = await self_update(g, tmp_path, PY)
    assert r.ok and r.restart
    assert r.commits == ["Pochi learns to say pwease", "Fix reddit"]
    assert ran(g, "merge --ff-only")
    assert ran(g, "yt-dlp gallery-dl")              # tools refreshed every time
    assert not ran(g, "-r requirements.txt")         # requirements unchanged: no reinstall


async def test_changed_requirements_are_installed(tmp_path):
    (tmp_path / ".git").mkdir()
    g = Git(diff=RunResult(0, "requirements.txt\nvid_down/app.py\n", ""))
    r = await self_update(g, tmp_path, PY)
    assert r.ok and ran(g, "-r requirements.txt")


async def test_already_up_to_date_with_same_tools_needs_no_restart(tmp_path):
    (tmp_path / ".git").mkdir()
    g = Git(**{"rev-parse @{u}": RunResult(0, "aaa111\n", "")})
    r = await self_update(g, tmp_path, PY)
    assert r.ok and not r.restart and r.commits == [] and not ran(g, "merge")


async def test_new_tool_version_alone_still_restarts(tmp_path):
    (tmp_path / ".git").mkdir()
    g = Git(**{"rev-parse @{u}": RunResult(0, "aaa111\n", ""),
               "pip tools": RunResult(0, "Successfully installed yt-dlp-2026.12.9\n", "")})
    r = await self_update(g, tmp_path, PY)
    assert r.ok and r.restart and r.tools_updated


async def test_not_a_git_install_explains_itself(tmp_path):
    r = await self_update(Git(), tmp_path, PY)
    assert not r.ok and "git" in r.message.lower()


async def test_local_edits_stop_the_update_before_touching_anything(tmp_path):
    (tmp_path / ".git").mkdir()
    g = Git(status=RunResult(0, " M vid_down/text/pochi.py\n", ""))
    r = await self_update(g, tmp_path, PY)
    assert not r.ok and "pochi.py" in r.message and not ran(g, "merge") and not ran(g, "pip")


async def test_fetch_failure_is_reported(tmp_path):
    (tmp_path / ".git").mkdir()
    r = await self_update(Git(fetch=RunResult(128, "", "fatal: could not read from remote")), tmp_path, PY)
    assert not r.ok and "GitHub" in r.message


from vid_down.core.updater import UpdateResult, update_reply  # noqa: E402


def test_reply_lists_changes_and_says_it_restarts():
    text = update_reply(UpdateResult(True, commits=["Pochi learns to say pwease", "Fix reddit"]))
    assert "2 new changes" in text and "• Pochi learns to say pwease" in text and "Restarting" in text


def test_reply_when_nothing_changed_or_tools_only():
    assert "Already up to date" in update_reply(UpdateResult(True))
    assert "yt-dlp" in update_reply(UpdateResult(True, tools_updated=True))


def test_reply_on_failure_shows_the_reason():
    assert update_reply(UpdateResult(False, "Couldn't reach GitHub.")).startswith("❌ Couldn't reach GitHub.")


def test_long_change_lists_are_cut():
    text = update_reply(UpdateResult(True, commits=[f"change {i}" for i in range(30)]))
    assert "change 0" in text and "change 29" not in text and "and 20 more" in text


from vid_down.core.updater import TOOLS, tools_due, update_tools, upgraded_versions  # noqa: E402


def test_versions_are_read_from_pip():
    out = "Collecting yt-dlp\nSuccessfully installed certifi-2026.1.1 gallery-dl-1.30.2 yt-dlp-2026.12.11\n"
    assert upgraded_versions(out) == ["gallery-dl 1.30.2", "yt-dlp 2026.12.11"]   # only Pochi's tools
    assert upgraded_versions("Requirement already satisfied: yt-dlp") == []


def test_streamlink_is_kept_fresh_too():
    assert set(TOOLS) == {"yt-dlp", "gallery-dl", "streamlink"}


async def test_update_tools_reports_what_changed(tmp_path):
    g = Git(**{"pip tools": RunResult(0, "Successfully installed yt-dlp-2026.12.11\n", "")})
    assert await update_tools(g, PY) == ["yt-dlp 2026.12.11"]
    assert ran(g, "--upgrade yt-dlp gallery-dl streamlink")


async def test_update_tools_failure_changes_nothing(tmp_path):
    assert await update_tools(Git(**{"pip tools": RunResult(1, "", "no network")}), PY) == []


def test_tools_are_checked_once_a_night_between_430_and_6():
    import time as _t
    def at(h, m, d=11):
        return _t.mktime((2026, 12, d, h, m, 0, 0, 0, -1))
    assert tools_due(at(4, 31), last_day=None) == "2026-12-11"
    assert tools_due(at(5, 50), last_day="2026-12-10") == "2026-12-11"
    assert tools_due(at(4, 31), last_day="2026-12-11") is None      # already done tonight
    assert tools_due(at(3, 0), last_day=None) is None and tools_due(at(6, 1), last_day=None) is None
