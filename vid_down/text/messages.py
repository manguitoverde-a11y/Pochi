"""Every message users see. The wording lives in one file per personality:

  pochi.py   the anime girl (default)
  normal.py  plain and short

Each person picks one in /settings. Code reads M.SOME_MESSAGE, which answers in the personality of whoever
the bot is talking to right now (set per update by the middleware and per job by the pipeline).
Admin-only replies (cookies, adding users, /status, /info) stay plain so they're always clear."""
from __future__ import annotations

import contextlib
from contextvars import ContextVar

from . import normal, pochi

PERSONAS = {"pochi": pochi, "normal": normal}
DEFAULT = "pochi"
ORDER = ("pochi", "normal")   # what the /settings button cycles through
PERSONA_NAMES = {"pochi": "Pochi (anime girl)", "normal": "Normal"}

persona_var: ContextVar[str] = ContextVar("persona", default=DEFAULT)


def current():
    return PERSONAS.get(persona_var.get(), PERSONAS[DEFAULT])


def __getattr__(name: str):
    if not name.isupper():
        raise AttributeError(name)
    try:
        return getattr(current(), name)
    except AttributeError:
        return getattr(PERSONAS[DEFAULT], name)


@contextlib.contextmanager
def speaking(persona: str | None):
    token = persona_var.set(persona or DEFAULT)
    try:
        yield
    finally:
        persona_var.reset(token)


def help_text(is_admin: bool) -> str:
    p = current()
    return p.HELP + ("\n\n" + p.HELP_ADMIN if is_admin else "")


def queue_message(pos: int, ig_wait_s: float | None, now: float) -> str:
    """'#2 in line', '#2 · insta in ~10m', or for long Instagram rests the clock time it should arrive."""
    import math
    import time as _time
    p = current()
    if not ig_wait_s:
        return p.QUEUED.format(pos=pos)
    if ig_wait_s >= 3600:
        return p.QUEUED_IG_AT.format(pos=pos, time=_time.strftime("%H:%M", _time.localtime(now + ig_wait_s)))
    return p.QUEUED_IG.format(pos=pos, mins=max(1, math.ceil(ig_wait_s / 60)))


def queued(pos: int, ig_wait_min: int | None = None) -> str:
    p = current()
    return p.QUEUED_IG.format(pos=pos, mins=ig_wait_min) if ig_wait_min else p.QUEUED.format(pos=pos)


def queued_exact(pos: int) -> str:
    return current().QUEUED_EXACT.format(pos=pos)


def trim_past_end(length: str) -> str:
    return current().TRIM_PAST_END.format(length=length)
