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
    "es": {
        "home": "⚙️ ¿Cómo te mando tus cosas?\nEscoge una, la puedes cambiar cuando quieras.\n\n"
                "🧼 Limpio: tu link se borra, los videos llegan nítidos\n"
                "🔗 Coleccionista: tu link queda en el texto del video, los carruseles de TikTok traen su canción\n"
                "🕵️ Privado: tu link se borra, todo llega borroso",
        "home_custom": "Ahora mismo: 🛠️ A tu manera (escogiste las cosas una por una)",
        "vibe_clean": "🧼 Limpio (el de siempre)",
        "vibe_collector": "🔗 Coleccionista",
        "vibe_private": "🕵️ Privado",
        "one_by_one": "🛠️ Escoger las cosas una por una",
        "boss": "👑 Patrón",
        "back": "‹ Atrás",
        "done_vibe_clean": "🧼 Elegiste Limpio. Tu link se borra y los videos llegan nítidos.",
        "done_vibe_collector": "🔗 Elegiste Coleccionista. Tu link queda en el texto de cada video, y los carruseles "
                               "de TikTok traen su canción.",
        "done_vibe_private": "🕵️ Elegiste Privado. Tu link se borra y todo llega borroso hasta que lo toques.",
        "done": "✅ Guardado: {answer}",
        "list": "🛠️ Una por una\nToca una para cambiarla.",
        "row_link": "🧹 Tu link · {value}",
        "row_spoiler": "🌫️ Blur · {value}",
        "row_music": "🎵 Canción de TikTok · {value}",
        "row_subs": "💬 Subtítulos · {value}",
        "row_style": "💅 Estilo de Pochi · {value}",
        "row_name": "🏷️ Usar mi nombre · {value}",
        "row_milestones": "🎉 Celebraciones · {value}",
        "short_link_delete": "Se borra", "short_link_caption": "En el texto", "short_link_keep": "Se queda",
        "short_spoiler_off": "Nunca", "short_spoiler_always": "Siempre", "short_spoiler_ask": "Tú escoges",
        "short_style_pochi": "Tierna", "short_style_normal": "Formal",
        "short_on": "Sí", "short_off": "No",
        "short_subs": "{flag} {lang}, {style}",
        "short_style_attach": "archivo", "short_style_burn": "incrustados",
        "lang_en": "Inglés", "lang_es": "Español", "lang_pt": "Portugués",
        "q_link": "🧹 Tu link\n\nCuando llegue tu video, ¿qué hago con el link que mandaste?",
        "a_link_delete": "🧹 Bórralo, deja el chat limpio",
        "a_link_caption": "🔗 Bórralo, pero ponlo en el texto del video",
        "a_link_keep": "📌 Déjalo en el chat",
        "q_spoiler": "🌫️ Blur\n\n¿Quieres que tus fotos y videos lleguen borrosos hasta que los toques?",
        "a_spoiler_off": "👀 Nunca, que se vean normal",
        "a_spoiler_always": "🌫️ Siempre ponles blur",
        "a_spoiler_ask": "🕵️‍♀️ Déjame escoger en cada video",
        "q_music": "🎵 Canción de TikTok\n\nLos carruseles de fotos de TikTok pueden venir con su canción. ¿La quieres?",
        "a_music_on": "🎵 Sí, con la canción",
        "a_music_off": "🔇 Sin canción",
        "q_subs": "💬 Subtítulos\n\n¿En qué idioma los busco y cómo te los mando?",
        "a_lang_en": "🇺🇸 Inglés", "a_lang_es": "🇪🇸 Español", "a_lang_pt": "🇧🇷 Portugués",
        "a_sstyle_attach": "📎 En un archivo junto al video (al instante)",
        "a_sstyle_burn": "🔥 Incrustados en el video (más lento)",
        "q_style": "💅 Estilo de Pochi\n\n¿Cómo quieres que te hable?",
        "a_style_pochi": "🌸 Tierna, como Pochi",
        "a_style_normal": "🎩 Formal, como un concierge",
        "q_name": "🏷️ Tu nombre\n\n¿Te puedo llamar por tu nombre de vez en cuando?",
        "a_name_on": "🏷️ Sí, usa mi nombre",
        "a_name_off": "🙅 No, solo apodos",
        "q_milestones": "🎉 Celebraciones\n\n¿Una fiestecita en tu descarga 10, 50, 100…?",
        "a_milestones_on": "🎉 Sí, celébralo",
        "a_milestones_off": "🙅 Sin fiestas",
    },
}


def t(key: str, **fields) -> str:
    table = TABLE.get(getattr(messages, "language", "en"), TABLE["en"])
    text = table.get(key, TABLE["en"][key])
    return text.format(**fields) if fields else text
