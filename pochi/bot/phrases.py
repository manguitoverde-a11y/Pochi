"""💬 /phrases: the boss chooses which of her lines Pochi uses, message by message.

Each message keeps at least MIN_ON lines on. Choices are saved by the line's text (kv "phrases_off"), so
new lines added later start on, and a line that was rewritten simply comes back on.
"""
from __future__ import annotations

import json

from ..text import messages as M

KV = "phrases_off"
MIN_ON = 3
PER_PAGE = 12
FLAGS = {"en": "🇺🇸", "es": "🇪🇸"}
NAMES = {"pochi": "Pochi 🌸", "normal": "Concierge 🎩"}
LABELS = {"THANKED": "🙏 Thanks", "QUEUED": "🎟️ In line", "WORKING": "⚙️ Working", "SENDING": "📦 Sending",
          "DOWNLOAD_FAILED": "❌ Failed", "NOT_FOUND": "🔍 Not found", "TOO_BIG": "🐘 Too big",
          "NO_LINK": "🔗 No link", "QUEUED_IG_AT": "📸 Insta wait", "QUEUED_EXACT": "🕒 Arrival time",
          "DOWNLOADING": "⬇️ Downloading", "PROCESSING": "🛠️ Processing", "COMPRESSING": "🗜️ Compressing",
          "WELCOME": "👋 Welcome", "START": "🌸 Start", "TIMED_OUT": "⏰ Timed out",
          "UNSUPPORTED": "🚫 Unsupported", "RECORDING": "🔴 Recording"}


def _module(voice: str, lang: str):
    return M.VOICES.get((voice, lang)) or M.PERSONAS[voice]


def keys(voice: str, lang: str) -> list[str]:
    """Her messages that have several lines to choose from, in this voice and language."""
    mod = _module(voice, lang)
    found = [k for k, v in vars(mod).items() if k.isupper() and isinstance(v, tuple) and len(v) > 1]
    order = list(LABELS)   # the everyday ones first, the rest after
    return sorted(found, key=lambda k: (order.index(k) if k in order else len(order), found.index(k)))


def label(key: str) -> str:
    return LABELS.get(key, key.replace("_", " ").capitalize())


def lines(voice: str, lang: str, key: str) -> tuple:
    """Every line of a message, the switched-off ones too."""
    token = M.persona_var.set(voice)
    old, M.language = M.language, lang
    try:
        return M.all_lines(key, getattr(_module(voice, lang), key))
    finally:
        M.language = old
        M.persona_var.reset(token)


def _is_off(voice, lang, key, line) -> bool:
    return (voice, lang, key, line) in M.off


async def load(db) -> None:
    """At startup: the lines the boss switched off."""
    try:
        M.off = {tuple(e) for e in json.loads(await db.kv_get(KV) or "[]")}
    except (ValueError, TypeError):
        M.off = set()


async def toggle(db, voice: str, lang: str, key_index: int, line_index: int) -> str | None:
    """Switch one line on or off. None when done, else why not (a short note for the boss)."""
    ks = keys(voice, lang)
    if not 0 <= key_index < len(ks):
        return "That button is old: send /phrases again."
    key = ks[key_index]
    all_ = lines(voice, lang, key)
    if not 0 <= line_index < len(all_):
        return "That button is old: send /phrases again."
    entry = (voice, lang, key, all_[line_index])
    if entry in M.off:
        M.off = M.off - {entry}
    else:
        on = sum(1 for line in all_ if not _is_off(voice, lang, key, line))
        if on <= MIN_ON:
            return f"Each message keeps at least {MIN_ON} lines on."
        M.off = M.off | {entry}
    await db.kv_set(KV, json.dumps(sorted(M.off)))
    return None


def home_view(voice: str, lang: str, page: int = 0) -> tuple[str, list]:
    """The list of her messages, a page at a time, with the voice switch and today's AI lines."""
    ks = keys(voice, lang)
    pages = max(1, (len(ks) + PER_PAGE - 1) // PER_PAGE)
    page = min(max(0, page), pages - 1)
    start = page * PER_PAGE
    buttons = [(label(k)[:20], f"pz:k:{voice}:{start + i}") for i, k in enumerate(ks[start:start + PER_PAGE])]
    rows = [buttons[i:i + 3] for i in range(0, len(buttons), 3)]
    nav = []
    if page > 0:
        nav.append(("‹ Back", f"pz:h:{voice}:{page - 1}"))
    if page < pages - 1:
        nav.append(("Next ›", f"pz:h:{voice}:{page + 1}"))
    if nav:
        rows.append(nav)
    other = "normal" if voice == "pochi" else "pochi"
    rows.append([(f"Switch to {NAMES[other]}", f"pz:v:{other}"), ("🧠 AI lines", "pz:ai")])
    text = (f"💬 Phrases · {NAMES[voice]} · {FLAGS.get(lang, lang)}\n"
            f"Pick a message to choose which lines she uses. Page {page + 1} of {pages}.")
    return text, rows


def key_view(voice: str, lang: str, key_index: int) -> tuple[str, list]:
    """One message: every line with ✅ on / ⬜ off, and a button per line to switch it."""
    ks = keys(voice, lang)
    key_index = min(max(0, key_index), len(ks) - 1)
    key = ks[key_index]
    all_ = lines(voice, lang, key)
    on = [not _is_off(voice, lang, key, line) for line in all_]
    out = [f"{label(key)} ({sum(on)} of {len(all_)} on)", ""]
    out += [f"{i + 1}. {'✅' if o else '⬜'} {line}" for i, (line, o) in enumerate(zip(all_, on))]
    out += ["", f"Tap a number to switch it. At least {MIN_ON} stay on."]
    buttons = [(f"{i + 1} {'✅' if o else '⬜'}", f"pz:t:{voice}:{key_index}:{i}") for i, o in enumerate(on)]
    rows = [buttons[i:i + 4] for i in range(0, len(buttons), 4)]
    rows.append([("‹ Back", f"pz:h:{voice}:{key_index // PER_PAGE}")])
    return "\n".join(out), rows
