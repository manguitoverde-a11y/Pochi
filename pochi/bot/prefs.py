"""Personal settings (/settings): stored per user in the database, shown as on/off buttons."""
from __future__ import annotations

import asyncio
import time

from ..opensubs import FLAGS, LANGS
from ..text import messages as M

SUB_LANG_DEFAULT = "es"   # 💬 Find subtitles: most friends speak Spanish
DEFAULTS = {"tiktok_music": False, "delete_link": True, "spoiler": False, "milestones": True, "use_name": True}
# The settings menu is plain for everyone: personalities are for downloads.
LABELS = {"tiktok_music": "🎵 TikTok music", "delete_link": "🧹 Delete my link", "spoiler": "🌫️ Spoiler blur",
          "milestones": "🎉 Milestones", "use_name": "🏷️ Use my name"}
PERSONA_BUTTON = "🎩 Concierge  {mark}"
SAVED = "Saved."

# A pop-up for every switch tap: what it's set to now, then what that means (Telegram allows 200 characters).
POPUPS = {
    ("spoiler", "off"): "⚪ Spoiler blur: never\nPhotos and videos arrive clear.",
    ("spoiler", "always"): "🟢 Spoiler blur: always\nEvery photo and video arrives blurred until it's tapped.",
    ("spoiler", "ask"): "🕵️‍♀️ Spoiler blur: per video\nEach download comes with a 🕵️‍♀️ Blur button for 1 minute. "
                        "Tap it to blur that one.",
    ("concierge", True): "🎩 Concierge: on\nPochi's messages are now calm and formal, like a hotel concierge.",
    ("concierge", False): "🌸 Concierge: off\nPochi is back to her sweet, cute self.",
    ("tiktok_music", True): "🎵 TikTok music: on\nPhoto slideshows from TikTok come with their song.",
    ("tiktok_music", False): "⚪ TikTok music: off\nPhoto slideshows from TikTok come without the song.",
    ("delete_link", True): "🧹 Delete my link: on\nYour link disappears once the video arrives.",
    ("delete_link", False): "⚪ Delete my link: off\nYour links stay in the chat.",
    ("delete_link", "delete"): "🧹 Delete my link: on\nYour link disappears once the video arrives.",
    ("delete_link", "caption"): "🔗 Delete my link: tuck it in the caption\nYour link disappears, and the video's "
                                "caption ends with a tappable 🔗 source.",
    ("delete_link", "keep"): "⚪ Delete my link: off\nYour links stay in the chat.",
    ("milestones", True): "🎉 Milestones: on\nA little party at your 10th, 50th, 100th… download.",
    ("milestones", False): "⚪ Milestones: off\nNo milestone messages.",
    ("use_name", True): "🏷️ Use my name: on\nPochi sometimes calls you by your name, or a cute version of it.",
    ("use_name", False): "⚪ Use my name: off\nPochi only uses pet names like cutie and bestie.",
    ("ai", True): "🧠 AI: on\nOnce a day, while she's idle, she writes fresh lines and uses them all day. "
                  "First time: a few minutes to download the model.",
    ("ai", False): "⚪ AI: off\nBack to her saved lines. Its memory is freed right away.",
    ("sub_style", "burn"): "🔥 Subtitles: burned in\nDrawn onto the video: they show everywhere, even in "
                           "Telegram. Takes about as long as the video.",
    ("sub_style", "attach"): "📎 Subtitles: as a file\nThe .srt comes right next to the video, instantly. "
                             "Telegram won't show it; VLC or MX Player will.",
    ("sub_lang", "en"): "🇺🇸 Subtitles: English\n💬 Find subtitles looks for English ones.",
    ("sub_lang", "es"): "🇪🇸 Subtitles: Spanish\n💬 Find subtitles looks for Spanish ones.",
    ("sub_lang", "pt"): "🇧🇷 Subtitles: Portuguese\n💬 Find subtitles looks for Portuguese ones.",
    ("everyone", True): "📢 Sharing: everyone\nEach friend sees a Share button under their own downloads.",
    ("everyone", False): "📢 Sharing: only you\nOnly you see the Share button.",
    ("torrents", True): "🏴‍☠️ Torrents: Everyone\nAnyone can send a magnet link (one torrent each at a time). "
                        "They all go through your Seedr space.",
    ("torrents", False): "🏴‍☠️ Torrents: Boss only\nOnly you can send magnet links.",
}


def popup(key: str, state) -> str:
    return POPUPS.get((key, state), SAVED)


class Prefs:
    def __init__(self, db, clock=time.time):
        self.db = db
        self.clock = clock
        self._lock = asyncio.Lock()

    async def get(self, user_id: int, key: str) -> bool:
        value = await self.db.pref_get(user_id, key)
        return DEFAULTS[key] if value is None else value == "1"

    async def all(self, user_id: int) -> dict[str, bool]:
        return {k: await self.get(user_id, k) for k in DEFAULTS}

    async def chosen(self, user_id: int) -> str:
        """Pochi, or the Concierge if they switched it on (an old Pochi-Bot / Alien Pochi pick is Pochi now)."""
        value = await self.db.pref_get(user_id, "persona")
        return value if value in M.PERSONAS else M.DEFAULT

    async def persona(self, user_id: int) -> str:
        return await self.chosen(user_id)

    async def next_persona(self, user_id: int) -> str:
        """The 🎩 Concierge switch: Pochi ⇄ Concierge."""
        new = "pochi" if await self.chosen(user_id) == "normal" else "normal"
        await self.db.pref_set(user_id, "persona", new)
        return new

    async def spoiler_mode(self, user_id: int) -> str:
        """🌫️ "off", "always" (an old 🟢 on), or "ask" (🕵️‍♀️ a Blur button under each download)."""
        value = await self.db.pref_get(user_id, "spoiler")
        return {"1": "always", "ask": "ask"}.get(value or "", "off")

    async def next_spoiler(self, user_id: int) -> str:
        """The 🌫️ switch: off → always → per video → off."""
        new = {"off": "always", "always": "ask", "ask": "off"}[await self.spoiler_mode(user_id)]
        await self.db.pref_set(user_id, "spoiler", {"off": "0", "always": "1", "ask": "ask"}[new])
        return new

    async def link_mode(self, user_id: int) -> str:
        """🧹 "delete" (the default, an old on), "caption" (🔗 deleted but tucked in the caption) or "keep"."""
        value = await self.db.pref_get(user_id, "delete_link")
        return {"0": "keep", "caption": "caption"}.get(value or "", "delete")

    async def set_link_mode(self, user_id: int, mode: str) -> None:
        await self.db.pref_set(user_id, "delete_link", {"delete": "1", "caption": "caption", "keep": "0"}[mode])

    async def set_spoiler(self, user_id: int, mode: str) -> None:
        await self.db.pref_set(user_id, "spoiler", {"off": "0", "always": "1", "ask": "ask"}[mode])

    async def set_flag(self, user_id: int, key: str, on: bool) -> None:
        await self.db.pref_set(user_id, key, "1" if on else "0")

    async def next_link_mode(self, user_id: int) -> str:
        """The 🧹 switch: delete → 🔗 caption → keep → delete."""
        new = {"delete": "caption", "caption": "keep", "keep": "delete"}[await self.link_mode(user_id)]
        await self.db.pref_set(user_id, "delete_link", {"delete": "1", "caption": "caption", "keep": "0"}[new])
        return new

    async def sub_lang(self, user_id: int) -> str:
        value = await self.db.pref_get(user_id, "sub_lang")
        return value if value in LANGS else SUB_LANG_DEFAULT

    async def sub_style(self, user_id: int) -> str:
        """📎 a file next to the video unless they chose 🔥 burned in (files are instant and light)."""
        return "burn" if await self.db.pref_get(user_id, "sub_style") == "burn" else "attach"

    async def next_sub_style(self, user_id: int) -> str:
        new = "burn" if await self.sub_style(user_id) == "attach" else "attach"
        await self.db.pref_set(user_id, "sub_style", new)
        return new

    async def next_sub_lang(self, user_id: int) -> str:
        """💬 en → es → pt → en."""
        now = await self.sub_lang(user_id)
        new = LANGS[(LANGS.index(now) + 1) % len(LANGS)]
        await self.db.pref_set(user_id, "sub_lang", new)
        return new

    async def toggle(self, user_id: int, key: str) -> bool:
        new = not await self.get(user_id, key)
        await self.db.pref_set(user_id, key, "1" if new else "0")
        return new


ON, OFF = "🟢", "⚪"


SPOILER_MARK = {"off": OFF, "always": ON, "ask": "🕵️‍♀️"}
LINK_MARK = {"delete": ON, "caption": "🔗", "keep": OFF}


BACK = [("‹ Back", "set:home")]
# 🗂️ /settings is a small menu: pick a topic, see only its switches (what each does pops up when tapped).
PAGES = {
    "home": "⚙️ Your settings\nPick a topic.",
    "dl": "📥 Downloads\n🎵 The song on TikTok photo posts\n🧹 Your link: 🟢 deleted · 🔗 tucked in the caption · ⚪ kept\n"
          "🌫️ Blur: ⚪ never · 🟢 always · 🕵️‍♀️ you choose",
    "subs": "💬 Subtitles\nLanguage: the one I look for\nStyle: 📎 a file (instant) or 🔥 burned in (slow)",
    "me": "🎀 Pochi\n🎩 Concierge: calm, formal messages\n🏷️ Your name: she calls you by it now and then\n"
          "🎉 Milestones: a party at your 10th, 50th, 100th…",
}
PAGE_OF = {"tiktok_music": "dl", "delete_link": "dl", "spoiler": "dl", "milestones": "me", "use_name": "me"}


def settings_view(values: dict[str, bool], persona: str = M.DEFAULT, is_boss: bool = False,
                  spoiler: str | None = None, sub_lang: str = SUB_LANG_DEFAULT, sub_style: str = "attach",
                  page: str = "home", link: str | None = None) -> tuple[str, list[list[tuple[str, str]]]]:
    """One page of the /settings menu (plain words for everyone; the boss also gets 👑 Boss on the topics)."""
    def switch(k: str) -> list:
        if k == "spoiler":
            mark = SPOILER_MARK[spoiler or ("always" if values.get(k, DEFAULTS[k]) else "off")]
        elif k == "delete_link":
            mark = LINK_MARK[link or ("delete" if values.get(k, DEFAULTS[k]) else "keep")]
        else:
            mark = ON if values.get(k, DEFAULTS[k]) else OFF
        return [(f"{LABELS[k]}  {mark}", f"pref:{k}")]
    if page == "dl":
        rows = [switch("tiktok_music"), switch("delete_link"), switch("spoiler"), BACK]
    elif page == "subs":
        rows = [[(f"💬 Language  {FLAGS.get(sub_lang, '')} {sub_lang.upper()}", "sublang:next")],
                [("💬 Style  " + ("📎 File" if sub_style == "attach" else "🔥 Burned in"), "substyle:next")], BACK]
    elif page == "me":
        rows = [[(PERSONA_BUTTON.format(mark=ON if persona == "normal" else OFF), "persona:next")],
                switch("use_name"), switch("milestones"), BACK]
    else:
        page = "home"
        rows = [[("📥 Downloads", "set:dl"), ("💬 Subtitles", "set:subs")],
                [("🎀 Pochi", "set:me")] + ([("👑 Boss", "boss:open")] if is_boss else [])]
    return PAGES[page], rows


AI_MARK = {"on": ON, "downloading": "⏳"}


BIG_MARK = {"on": ON, "building": "⏳", "starting": "⏳"}
BIG_LINE = {"on": "🚀 Big files: on · up to 2 GB",
            "building": "🚀 Big files: setting up…",
            "starting": "🚀 Big files: switching on…",
            "off": "🚀 Big files: off · 50 MB limit\nTap 🚀 to send up to 2 GB."}


def boss_view(budget: int, used: int, ai: str = "off", ai_summary: str = "",
              ai_model: str = "", big: str = "off", torrents_everyone: bool = False
              ) -> tuple[str, list[list[tuple[str, str]]]]:
    """The boss's page (plain words, no persona)."""
    text = (f"👑 Boss settings\n\n📸 Instagram used today: {used} / {budget}\nChange the daily limit with ➖ / ➕.\n\n"
            + BIG_LINE.get(big, BIG_LINE["off"])
            + (f"\n\n{ai_summary}" if ai_summary else ""))
    return text, [[("➖ 5", "igb:-5"), (f"📸 {budget}/day", "noop"), ("➕ 5", "igb:+5")],
                  [(f"🚀 Big files  {BIG_MARK.get(big, OFF)}", "big:ask")],
                  [(f"🧠 AI (experimental)  {AI_MARK.get(ai, OFF)}", "ai:toggle")],
                  [("🏴‍☠️ Torrents  " + ("👥 Everyone" if torrents_everyone else "👑 Boss only"), "tor:toggle")],
                  BACK]


def big_confirm_on() -> tuple[str, list]:
    """🚀 Asked before turning big files on, so a stray tap does nothing."""
    return ("🚀 Turn on big files?\n\n"
            "• Videos up to 2 GB\n"
            "• Short ones still squeezed\n"
            "  to 40 MB (WhatsApp-friendly)\n"
            "• First time: setup takes\n"
            "  about 30–60 min\n\n"
            "⚠️ Downloads pause for a\n"
            "moment while I switch.",
            [[("✅ Yes, turn on", "big:on"), ("❌ Cancel", "big:cancel")]])


def big_confirm_off(mins: int) -> tuple[str, list]:
    """🚀 Asked before turning big files off."""
    pause = (f"⚠️ I'll pause for {mins} min\n(Telegram's rule). Links sent\nmeanwhile wait in line.\n\n"
             if mins else "")
    return ("🚀 Turn off big files?\n\n"
            "• Back to the 50 MB limit\n"
            "• Frees the Pi's RAM and CPU\n"
            "• Turn it on again anytime\n\n" + pause + "Videos already sent stay.",
            [[("⬇️ Yes, turn off", "big:off"), ("Keep it on", "big:cancel")]])


# --- 🗂️ /settings: pick a vibe, or one question at a time (copy in text/menus.py) ---------------------
from ..opensubs import FLAGS as _FLAGS   # noqa: E402
from ..text.menus import t as _t         # noqa: E402

# Each question: its answers as (stored value, callback key); subs has two groups on one screen.
QUESTIONS = {
    "link": [("link", ("delete", "caption", "keep"))],
    "spoiler": [("spoiler", ("off", "always", "ask"))],
    "music": [("music", ("on", "off"))],
    "subs": [("lang", tuple(LANGS)), ("sstyle", ("attach", "burn"))],
    "style": [("style", ("pochi", "normal"))],
    "name": [("name", ("on", "off"))],
    "milestones": [("milestones", ("on", "off"))],
}
KEYS = tuple(QUESTIONS)


def _onoff(v) -> str:
    return "on" if v else "off"


def _current(group: str, state: dict) -> str:
    return {"link": state["link"], "spoiler": state["spoiler"], "music": _onoff(state["music"]),
            "lang": state["sub_lang"], "sstyle": state["sub_style"], "style": state["persona"],
            "name": _onoff(state["use_name"]), "milestones": _onoff(state["milestones"])}[group]


def _ticked(label: str) -> str:
    """The answer that's on now: its emoji becomes ✅ (a flag, two symbols, goes whole)."""
    head, _, rest = label.partition(" ")
    return f"✅ {rest}" if rest else f"✅ {label}"


def home_view(vibe: str, is_boss: bool) -> tuple[str, list]:
    text = _t("home") + (f"\n\n{_t('home_custom')}" if vibe == "custom" else "")
    rows = []
    for name in ("clean", "collector", "private"):
        label = _t(f"vibe_{name}")
        rows.append([(f"✅ {label}" if name == vibe else label, f"vibe:{name}")])
    rows.append([(_t("one_by_one"), "set:list")])
    if is_boss:
        rows.append([(_t("boss"), "boss:open")])
    return text, rows


def list_view(state: dict) -> tuple[str, list]:
    subs = _t("short_subs", flag=_FLAGS.get(state["sub_lang"], ""), lang=_t(f"lang_{state['sub_lang']}"),
              style=_t(f"short_style_{state['sub_style']}"))
    values = {"link": _t(f"short_link_{state['link']}"), "spoiler": _t(f"short_spoiler_{state['spoiler']}"),
              "music": _t(f"short_{_onoff(state['music'])}"), "subs": subs,
              "style": _t(f"short_style_{state['persona']}"), "name": _t(f"short_{_onoff(state['use_name'])}"),
              "milestones": _t(f"short_{_onoff(state['milestones'])}")}
    rows = [[(_t(f"row_{k}", value=values[k]), f"q:{k}")] for k in KEYS]
    rows.append([(_t("back"), "set:home")])
    return _t("list"), rows


def question_view(key: str, state: dict) -> tuple[str, list]:
    rows = []
    for group, answers in QUESTIONS[key]:
        now = _current(group, state)
        for value in answers:
            label = _t(f"a_{group}_{value}")
            rows.append([(_ticked(label) if value == now else label, f"a:{group}:{value}")])
    rows.append([(_t("back"), "set:list")])
    return _t(f"q_{key}"), rows


def done_text(key: str, value: str) -> str:
    """What changed, in a sentence (shown above the screen right after a tap)."""
    if key == "vibe":
        return _t(f"done_vibe_{value}")
    label = _t(f"a_{key}_{value}")
    return _t("done", answer=label.partition(" ")[2] or label)
