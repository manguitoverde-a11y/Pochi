"""🗂️ /settings: pick a vibe on the home screen, or change things one by one (one question per screen)."""
from pochi.bot.prefs import KEYS, done_text, home_view, list_view, question_view

STATE = {"link": "delete", "spoiler": "off", "music": False, "sub_lang": "es", "sub_style": "attach",
         "persona": "pochi", "use_name": True, "milestones": True}


def labels(rows):
    return [b[0] for row in rows for b in row]


def test_home_lists_three_vibes_with_a_tick_on_the_current_one():
    text, rows = home_view("collector", is_boss=False)
    got = [r[0][0] for r in rows]
    assert got[:3] == ["🧼 Clean (the usual)", "✅ 🔗 Collector", "🕵️ Private"]
    assert got[3] == "🛠️ Choose things one by one" and "👑" not in "".join(labels(rows))
    assert "Clean:" in text and "Collector:" in text and "Private:" in text
    assert [r[0][1] for r in rows] == ["vibe:clean", "vibe:collector", "vibe:private", "set:list"]


def test_custom_shows_on_home_without_a_tick():
    text, rows = home_view("custom", is_boss=True)
    assert "🛠️ Custom" in text and not any(b.startswith("✅") for b in labels(rows))
    assert rows[-1][-1] == ("👑 Boss", "boss:open")


def test_list_shows_each_answer_in_words():
    text, rows = list_view(STATE)
    assert rows[0][0] == ("🧹 Your link · Deleted", "q:link")
    assert ("🌫️ Blur · Never", "q:spoiler") in [b for row in rows for b in row]
    assert ("💬 Subtitles · 🇪🇸 Spanish, file", "q:subs") in [b for row in rows for b in row]
    assert rows[-1][0] == ("‹ Back", "set:home")


def test_a_question_has_full_sentence_answers_and_a_tick():
    text, rows = question_view("link", STATE)
    assert "what should I do with the link" in text
    assert [r[0][0] for r in rows[:3]] == ["✅ Delete it, keep the chat clean",
                                           "🔗 Delete it, but put it in the caption", "📌 Leave it in the chat"]
    assert rows[0][0][1] == "a:link:delete" and rows[-1][0] == ("‹ Back", "set:list")


def test_subtitles_ask_language_and_style_on_one_screen():
    _, rows = question_view("subs", {**STATE, "sub_style": "burn"})
    got = labels(rows)
    assert "✅ 🇪🇸 Spanish" not in got and any(b.startswith("✅") and "Spanish" in b for b in got)
    assert any(b.startswith("✅") and "Burned" in b for b in got)


def test_the_answer_shows_what_changed():
    assert done_text("link", "caption").startswith("✅") and "caption" in done_text("link", "caption")
    assert done_text("vibe", "private").startswith("🕵️")


def test_every_callback_fits_telegram():
    views = [home_view("clean", True), list_view(STATE), *(question_view(k, STATE) for k in KEYS)]
    assert all(len(d.encode()) <= 64 for _, rows in views for row in rows for _, d in row)
