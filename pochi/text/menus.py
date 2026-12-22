"""🗂️ The /settings screens: plain, friendly words, the same for both voices, in the boss's language.

t("key") reads the table for the language Pochi speaks right now (messages.language)."""
from __future__ import annotations

from . import messages

TABLE: dict[str, dict[str, str]] = {
    "en": {
        "home": "⚙️ How should I send your stuff?\nPick one, you can change it anytime.\n\n"
                "🧼 Clean: your link gets deleted, videos arrive clear\n"
                "🔗 Collector: your link goes in the caption, TikTok photo posts come with their song\n"
                "🕵️ Private: your link gets deleted, everything arrives blurred",
        "home_custom": "Right now: 🛠️ Custom (you picked things one by one)",
        "vibe_clean": "🧼 Clean (the usual)",
        "vibe_collector": "🔗 Collector",
        "vibe_private": "🕵️ Private",
        "one_by_one": "🛠️ Choose things one by one",
        "boss": "👑 Boss",
        "back": "‹ Back",
        "done_vibe_clean": "🧼 Clean it is. Your link gets deleted and videos arrive clear.",
        "done_vibe_collector": "🔗 Collector it is. Your link stays in each caption, and TikTok photo posts "
                               "come with their song.",
        "done_vibe_private": "🕵️ Private it is. Your link gets deleted and everything arrives blurred "
                             "until you tap it.",
        "done": "✅ Saved: {answer}",
        "list": "🛠️ One by one\nTap one to change it.",
        # the list: what each setting is, then its answer in a word or two
        "row_link": "🧹 Your link · {value}",
        "row_spoiler": "🌫️ Blur · {value}",
        "row_music": "🎵 TikTok song · {value}",
        "row_subs": "💬 Subtitles · {value}",
        "row_style": "💅 Pochi's style · {value}",
        "row_name": "🏷️ Use my name · {value}",
        "row_milestones": "🎉 Milestones · {value}",
        "short_link_delete": "Deleted", "short_link_caption": "In the caption", "short_link_keep": "Kept",
        "short_spoiler_off": "Never", "short_spoiler_always": "Always", "short_spoiler_ask": "You choose",
        "short_style_pochi": "Cute", "short_style_normal": "Formal",
        "short_on": "Yes", "short_off": "No",
        "short_subs": "{flag} {lang}, {style}",
        "short_style_attach": "file", "short_style_burn": "burned in",
        "lang_en": "English", "lang_es": "Spanish", "lang_pt": "Portuguese",
        # one question per screen
        "q_link": "🧹 Your link\n\nWhen your video arrives, what should I do with the link you sent?",
        "a_link_delete": "🧹 Delete it, keep the chat clean",
        "a_link_caption": "🔗 Delete it, but put it in the caption",
        "a_link_keep": "📌 Leave it in the chat",
        "q_spoiler": "🌫️ Blur\n\nShould your photos and videos arrive blurred until you tap them?",
        "a_spoiler_off": "👀 Never, show them clear",
        "a_spoiler_always": "🌫️ Always blur them",
        "a_spoiler_ask": "🕵️‍♀️ Let me choose for each video",
        "q_music": "🎵 TikTok song\n\nTikTok photo posts can come with their song. Want it?",
        "a_music_on": "🎵 Yes, add the song",
        "a_music_off": "🔇 No song",
        "q_subs": "💬 Subtitles\n\nWhich language should I look for, and how should they come?",
        "a_lang_en": "🇺🇸 English", "a_lang_es": "🇪🇸 Spanish", "a_lang_pt": "🇧🇷 Portuguese",
        "a_sstyle_attach": "📎 As a file next to the video (instant)",
        "a_sstyle_burn": "🔥 Burned into the video (slow)",
        "q_style": "💅 Pochi's style\n\nHow should I talk to you?",
        "a_style_pochi": "🌸 Cute, like Pochi",
        "a_style_normal": "🎩 Formal, like a concierge",
        "q_name": "🏷️ Your name\n\nCan I call you by your name now and then?",
        "a_name_on": "🏷️ Yes, use my name",
        "a_name_off": "🙅 No, just nicknames",
        "q_milestones": "🎉 Milestones\n\nA little party at your 10th, 50th, 100th… download?",
        "a_milestones_on": "🎉 Yes, celebrate",
        "a_milestones_off": "🙅 No parties",
    },
}


def t(key: str, **fields) -> str:
    table = TABLE.get(getattr(messages, "language", "en"), TABLE["en"])
    text = table.get(key, TABLE["en"][key])
    return text.format(**fields) if fields else text
