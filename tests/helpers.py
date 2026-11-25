"""Builders shared by source/pipeline tests."""
from __future__ import annotations

import random

from vid_down.config import load_settings
from vid_down.core.models import Job, JobContext
from vid_down.guards.instagram import InstagramGuard
from vid_down.guards.session import SessionState


def settings(tmp_path=None, **over):
    env = {"BOT_TOKEN": "1:a", "API_ID": "1", "API_HASH": "h", "VID_DOWN_ADMIN_ID": "1",
           "VID_DOWN_IG_USER_AGENT": "UA/1"}
    if tmp_path is not None:
        env["VID_DOWN_DATA_DIR"] = str(tmp_path / "data")
        env["VID_DOWN_RAM_SCRATCH"] = str(tmp_path / "ram")
    env.update({"VID_DOWN_" + k.upper(): str(v) for k, v in over.items()})
    return load_settings(env)


class Clock:
    def __init__(self, t=1_000_000.0):
        self.t = t

    def __call__(self):
        return self.t

    def advance(self, s):
        self.t += s


def make_ctx(tmp_path, db, runner, http=None, clock=None, **over):
    clock = clock or Clock()
    s = settings(tmp_path, **over)
    sessions = SessionState(db, clock)
    guard = InstagramGuard(db, sessions, s, clock=clock, rng=random.Random(0))
    reports = []

    async def report(stage):
        reports.append(stage)
    job = Job(id="JOB001", user_id=1, chat_id=1, message_id=1, kind="link", payload={}, site="x")
    wd = tmp_path / "work"
    wd.mkdir(exist_ok=True)
    ctx = JobContext(job=job, workdir=wd, settings=s, runner=runner, ig_guard=guard, sessions=sessions,
                     http=http, report=report)
    ctx.reports = reports
    return ctx
