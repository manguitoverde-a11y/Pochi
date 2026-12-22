"""🗂️ What a tap in /settings does: save the answer (if any) and say which screen comes next.

Kept apart from aiogram so it can be tested on its own (routes_settings.py only passes taps in)."""
from __future__ import annotations

from .prefs import KEYS, QUESTIONS, done_text, home_view, list_view, question_view
from .vibes import VIBES, apply_vibe, current_vibe

# which question each answer group belongs to (subs has two groups)
_QUESTION_OF = {group: key for key, groups in QUESTIONS.items() for group, _ in groups}


async def _state(prefs, uid: int) -> dict:
    return {"link": await prefs.link_mode(uid), "spoiler": await prefs.spoiler_mode(uid),
            "music": await prefs.get(uid, "tiktok_music"), "sub_lang": await prefs.sub_lang(uid),
            "sub_style": await prefs.sub_style(uid), "persona": await prefs.persona(uid),
            "use_name": await prefs.get(uid, "use_name"), "milestones": await prefs.get(uid, "milestones")}


async def _save(prefs, uid: int, group: str, value: str) -> None:
    if group == "link":
        await prefs.set_link_mode(uid, value)
    elif group == "spoiler":
        await prefs.set_spoiler(uid, value)
    elif group in ("music", "name", "milestones"):
        key = {"music": "tiktok_music", "name": "use_name", "milestones": "milestones"}[group]
        await prefs.set_flag(uid, key, value == "on")
    elif group == "lang":
        await prefs.db.pref_set(uid, "sub_lang", value)
    elif group == "sstyle":
        await prefs.db.pref_set(uid, "sub_style", value)
    elif group == "style":
        await prefs.db.pref_set(uid, "persona", value)


async def screen(prefs, uid: int, data: str, is_boss: bool) -> tuple[str, list]:
    """The screen to show after a tap (callback data). Anything unknown (an old button) shows home."""
    kind, _, rest = data.partition(":")
    if kind == "vibe" and rest in VIBES:
        await apply_vibe(prefs, uid, rest)
        text, rows = home_view(rest, is_boss)
        return done_text("vibe", rest), rows
    if kind == "set" and rest == "list":
        return list_view(await _state(prefs, uid))
    if kind == "q" and rest in KEYS:
        return question_view(rest, await _state(prefs, uid))
    if kind == "a":
        group, _, value = rest.partition(":")
        key = _QUESTION_OF.get(group)
        if key and value in dict(QUESTIONS[key])[group]:
            await _save(prefs, uid, group, value)
            text, rows = question_view(key, await _state(prefs, uid))
            return f"{done_text(group, value)}\n\n{text}", rows
    return home_view(await current_vibe(prefs, uid), is_boss)
