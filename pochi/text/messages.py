"""Every message users see. The wording lives in one file per personality:

  pochi.py   the anime girl (default)
  normal.py  plain and short

Each person picks one in /settings. Code reads M.SOME_MESSAGE, which answers in the personality of whoever
the bot is talking to right now (set per update by the middleware and per job by the pipeline).
Admin-only replies (cookies, adding users, /status, /info) stay plain so they're always clear."""
from __future__ import annotations

import contextlib
import random
from contextvars import ContextVar

from . import normal, normal_es, pochi, pochi_es

PERSONAS = {"pochi": pochi, "normal": normal}   # an old pick (Pochi-Bot, Alien Pochi) falls back to Pochi
# 🌐 One language for everyone, chosen by the boss (👑 Boss → 🌐). Each voice has a file per language.
LANGUAGES = ("en", "es")
VOICES = {("pochi", "en"): pochi, ("normal", "en"): normal, ("pochi", "es"): pochi_es, ("normal", "es"): normal_es}
language = "en"
DEFAULT = "pochi"
ORDER = ("pochi", "normal")   # the 🎩 Concierge switch in /settings flips between these
PERSONA_NAMES = {"pochi": "Pochi 🌸", "normal": "Concierge 🎩"}

persona_var: ContextVar[str] = ContextVar("persona", default=DEFAULT)


def current():
    return PERSONAS.get(persona_var.get(), PERSONAS[DEFAULT])


def _raw(name: str):
    """This voice in the boss's language; a line not written there yet comes from the same voice in English."""
    voice = persona_var.get() if persona_var.get() in PERSONAS else DEFAULT
    for mod in (VOICES.get((voice, language)), PERSONAS[voice], PERSONAS[DEFAULT]):
        if mod is not None and hasattr(mod, name):
            return getattr(mod, name)
    raise AttributeError(name)


async def load_language(db) -> None:
    """At startup: the language the boss picked (kv "language"), English if never set."""
    global language
    value = await db.kv_get("language")
    language = value if value in LANGUAGES else "en"


async def set_language(db, lang: str) -> None:
    global language
    if lang not in LANGUAGES:
        raise ValueError(lang)
    await db.kv_set("language", lang)
    language = lang


_bags: dict[tuple, list] = {}   # 🔁 lines not used yet, per pool
_last: dict[tuple, str] = {}    # the last line each pool gave


def from_bag(lines: tuple):
    """A random line, but never the same one twice until every line has been used, and never the same one
    twice in a row when the bag starts over (like shuffling a deck of cards)."""
    bag = _bags.get(lines)
    if not bag:
        bag = list(lines)
        random.shuffle(bag)
        if len(bag) > 1 and bag[-1] == _last.get(lines):
            bag[0], bag[-1] = bag[-1], bag[0]
        _bags[lines] = bag
        while len(_bags) > 1000:
            _bags.pop(next(iter(_bags)))
    _last[lines] = line = bag.pop()
    while len(_last) > 1000:
        _last.pop(next(iter(_last)))
    return line


choose = from_bag   # tests swap this for a predictable pick


def _pick(value):
    """Pochi keeps several lines for most messages (a tuple): any read picks one at random."""
    return choose(value) if isinstance(value, tuple) else value


ai = None   # 🧠 experimental: ai.writer.AiLines when the boss turns the AI on
keepers: dict[tuple[str, str, str], tuple] = {}   # ⭐ (voice, language, message) -> AI lines the boss kept


def _voice() -> str:
    return persona_var.get() if persona_var.get() in PERSONAS else DEFAULT


off: set[tuple[str, str, str, str]] = set()   # 💬 (voice, language, message, line) the boss switched off (/phrases)


def all_lines(name: str, value=None):
    """Her saved lines plus the ones the boss ⭐ kept from the AI, in this voice and language (none left out)."""
    value = _raw(name) if value is None else value
    extra = keepers.get((_voice(), language, name))
    if not extra or not isinstance(value, tuple):
        return value
    return value + tuple(extra)


def _with_keepers(name: str, value):
    """The lines she uses: all of them, minus the ones the boss switched off in /phrases."""
    value = all_lines(name, value)
    if not off or not isinstance(value, tuple):
        return value
    voice = _voice()
    used = tuple(line for line in value if (voice, language, name, line) not in off)
    return used or value


def _line(name: str):
    """A fresh AI-written line when one is ready (not for Normal), else one of the saved lines."""
    if ai is not None and persona_var.get() != "normal":
        got = ai.take(persona_var.get(), name)
        if got:
            return got
    return _pick(_with_keepers(name, _raw(name)))


def pool(name: str) -> tuple:
    """All the lines this personality has for a message (status messages pick one per job from this)."""
    value = _with_keepers(name, _raw(name))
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


# 🗂️ /help is a small menu: pick a topic, read only that one, ‹ Back.
BOSS_TOPICS = [[("👥 People", "people"), ("🔧 Upkeep", "upkeep"), ("🎨 Looks", "looks")]]
BOSS_PAGES = ("boss", "people", "upkeep", "looks")


def help_view(is_admin: bool, page: str = "home") -> tuple[str, list]:
    """One page of /help in the person's voice, with its buttons (callback data: help:<page>)."""
    pages = _raw("HELP_PAGES")
    if page not in pages or page in BOSS_PAGES and not is_admin:
        page = "home"
    if page == "home":
        rows = [[(label, f"help:{key}") for label, key in row] for row in _raw("HELP_TOPICS")]
        if is_admin:
            rows[-1].append(("👑 Boss", "help:boss"))
    elif page == "boss":
        rows = [[(label, f"help:{key}") for label, key in row] for row in BOSS_TOPICS] + [[(_raw("BACK"), "help:home")]]
    else:
        rows = [[(_raw("BACK"), "help:boss" if page in BOSS_PAGES else "help:home")]]
    return pages[page], rows


def help_text(is_admin: bool) -> str:
    """Every page of /help in one piece (what the menu can show, for checks and the FAQ)."""
    pages = _raw("HELP_PAGES")
    keys = [k for k in pages if k not in BOSS_PAGES or is_admin]
    return "\n\n".join(pages[k] for k in keys)


def queue_message(pos: int, ig_wait_s: float | None, now: float, site: str = "instagram") -> str:
    """'#2 in line', or the clock time it should arrive ('around 19:42'): Instagram's rest, or 🟧 Reddit's
    line (QUEUED_LATER never names the pause)."""
    import math
    import time as _time
    if not ig_wait_s:
        return _line("QUEUED").format(pos=pos)
    eta = math.ceil((now + ig_wait_s) / 60) * 60   # round up to the next minute
    key = "QUEUED_LATER" if site == "reddit" else "QUEUED_IG_AT"
    return _line(key).format(pos=pos, time=_time.strftime("%H:%M", _time.localtime(eta)))



def queued_exact(pos: int) -> str:
    return _line("QUEUED_EXACT").format(pos=pos)


def trim_past_end(length: str) -> str:
    return _line("TRIM_PAST_END").format(length=length)
