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


def queued(pos: int, ig_wait_min: int | None = None) -> str:
    p = current()
    return p.QUEUED_IG.format(pos=pos, mins=ig_wait_min) if ig_wait_min else p.QUEUED.format(pos=pos)


def queued_exact(pos: int) -> str:
    return current().QUEUED_EXACT.format(pos=pos)


def trim_past_end(length: str) -> str:
    return current().TRIM_PAST_END.format(length=length)
