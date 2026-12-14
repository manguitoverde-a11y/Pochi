"""Every message users see. The wording lives in one file per personality:

  pochi.py   the anime girl (default)
  normal.py  plain and short
  robot.py   Pochi-Bot, a sci-fi robot terminal
  alien.py   Alien Pochi, a superior and formal alien

Each person picks one in /settings. Code reads M.SOME_MESSAGE, which answers in the personality of whoever
the bot is talking to right now (set per update by the middleware and per job by the pipeline).
Admin-only replies (cookies, adding users, /status, /info) stay plain so they're always clear."""
from __future__ import annotations

import contextlib
import random
from contextvars import ContextVar

from . import alien, normal, pochi, robot

PERSONAS = {"pochi": pochi, "normal": normal, "robot": robot, "alien": alien}
DEFAULT = "pochi"
ORDER = ("pochi", "normal", "robot", "alien")   # what the /settings button cycles through
PERSONA_NAMES = {"pochi": "Pochi 🌸", "normal": "Normal 💬", "robot": "Pochi-Bot 🤖", "alien": "Alien Pochi 👽"}

persona_var: ContextVar[str] = ContextVar("persona", default=DEFAULT)


def current():
    return PERSONAS.get(persona_var.get(), PERSONAS[DEFAULT])


def _raw(name: str):
    try:
        return getattr(current(), name)
    except AttributeError:
        return getattr(PERSONAS[DEFAULT], name)


choose = random.choice   # tests swap this for a predictable pick


def _pick(value):
    """Pochi keeps several lines for most messages (a tuple): any read picks one at random."""
    return choose(value) if isinstance(value, tuple) else value


ai = None   # 🧠 experimental: ai.writer.AiLines when the boss turns the AI on


def _line(name: str):
    """A fresh AI-written line when one is ready (not for Normal), else one of the saved lines."""
    if ai is not None and persona_var.get() != "normal":
        got = ai.take(persona_var.get(), name)
        if got:
            return got
    return _pick(_raw(name))


def pool(name: str) -> tuple:
    """All the lines this personality has for a message (status messages pick one per job from this)."""
    value = _raw(name)
    return value if isinstance(value, tuple) else (value,)


def __getattr__(name: str):
    if not name.isupper():
        raise AttributeError(name)
    return _line(name)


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
    """'#2 in line', or for Instagram the clock time it should arrive ('around 19:42')."""
    import math
    import time as _time
    if not ig_wait_s:
        return _line("QUEUED").format(pos=pos)
    eta = math.ceil((now + ig_wait_s) / 60) * 60   # round up to the next minute
    return _line("QUEUED_IG_AT").format(pos=pos, time=_time.strftime("%H:%M", _time.localtime(eta)))



def queued_exact(pos: int) -> str:
    return _line("QUEUED_EXACT").format(pos=pos)


def trim_past_end(length: str) -> str:
    return _line("TRIM_PAST_END").format(length=length)
