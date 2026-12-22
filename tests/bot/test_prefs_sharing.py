"""Personal /settings and sharing to a linked Telegram channel (aiogram-free parts)."""
import pytest

from pochi.bot.prefs import Prefs, settings_view
from pochi.bot.sharing import Sharing
from pochi.delivery.telegram import SentFile
from pochi.storage.db import Database
from pochi.text import messages as M

pytestmark = pytest.mark.anyio
ADMIN = 1


@pytest.fixture
async def db(tmp_path):
    d = await Database.open(tmp_path / "p.db")
    yield d
    await d.close()


async def test_prefs_defaults_toggle_and_persist(db, tmp_path):
    p = Prefs(db)
    assert await p.get(5, "tiktok_music") is False and await p.get(5, "delete_link") is True
    assert await p.toggle(5, "tiktok_music") is True
    assert await Prefs(db).get(5, "tiktok_music") is True          # stored, survives restart
    assert await p.get(6, "tiktok_music") is False                 # per person


async def test_settings_view():
    """The switches live on their topic's page now (🗂️ see tests/bot/test_menus.py)."""
    text, rows = settings_view({"tiktok_music": False, "delete_link": True, "spoiler": False}, page="dl")
    assert text.startswith("📥 Downloads")
    assert rows[:3] == [[("🎵 TikTok music  ⚪", "pref:tiktok_music")], [("🧹 Delete my link  🟢", "pref:delete_link")],
                        [("🌫️ Spoiler blur  ⚪", "pref:spoiler")]]


class Api:
    def __init__(self):
        self.calls = []

    async def add_buttons(self, chat_id, message_id, rows):
        self.calls.append(("buttons", chat_id, message_id, rows))

    async def send_text(self, chat_id, text, reply_to=None, buttons=None):
        self.calls.append(("text", chat_id, text, buttons))
        return 99

    async def delete(self, chat_id, message_id):
        self.calls.append(("delete", chat_id, message_id))

    async def send_cached_one(self, chat_id, f, caption):
        self.calls.append(("post_one", chat_id, f.file_id, caption))
        return [500]

    async def send_cached_group(self, chat_id, files, caption):
        self.calls.append(("post_group", chat_id, [f.file_id for f in files], caption))
        return [501, 502]


async def linked(db, api=None, everyone=False):
    s = Sharing(db, api or Api(), ADMIN)
    assert "Linked" in await s.link(-100777, "Mango Vidz", by=ADMIN)
    if everyone:
        await s.set_everyone(True)
    return s


async def test_only_the_admin_can_link_a_channel(db):
    s = Sharing(db, Api(), ADMIN)
    assert await s.link(-100777, "Mango Vidz", by=42) is None and await s.channel() is None
    await s.link(-100777, "Mango Vidz", by=ADMIN)
    assert await s.channel() == (-100777, "Mango Vidz")
    await s.unlink()
    assert await s.channel() is None


async def test_no_channel_no_button(db):
    api = Api()
    await Sharing(db, api, ADMIN).offer(ADMIN, ADMIN, [SentFile("video", "F1")], "cap", [10])
    assert api.calls == []


async def test_single_video_gets_the_share_row_back(db):
    """It doesn't touch the message itself: the 🔘 button board shows it (brief, 30 s)."""
    api = Api()
    s = await linked(db, api)
    rows = await s.offer(ADMIN, ADMIN, [SentFile("video", "F1")], "cap", [10])
    assert api.calls == []
    label, data = rows[0][0]
    assert label == "📢 Share to Mango Vidz" and data.startswith("share:")


async def test_album_gets_a_small_message_with_the_button(db):
    api = Api()
    s = await linked(db, api)
    await s.offer(ADMIN, ADMIN, [SentFile("photo", "A"), SentFile("photo", "B")], "cap", [10, 11])
    kind, chat, text, buttons = api.calls[0]
    assert kind == "text" and text == M.SHARE_PROMPT.format(channel="Mango Vidz") and buttons[0][0][1].startswith("share:")


async def test_friends_only_get_the_button_when_allowed(db):
    api = Api()
    s = await linked(db, api)
    assert await s.offer(42, 42, [SentFile("video", "F1")], "cap", [10]) == []
    await s.set_everyone(True)
    assert await s.offer(42, 42, [SentFile("video", "F1")], "cap", [10])


async def test_share_posts_the_same_files_once(db):
    api = Api()
    s = await linked(db, api)
    await s.offer(ADMIN, ADMIN, [SentFile("photo", "A"), SentFile("photo", "B")], "cap", [10, 11])
    token = api.calls[0][3][0][0][1].split(":", 1)[1]
    text, done = await s.share(token, ADMIN)
    assert done and text == M.SHARED.format(channel="Mango Vidz")
    assert ("post_group", -100777, ["A", "B"], "cap") in api.calls
    assert await s.share(token, ADMIN) == (M.SHARE_ALREADY, False)


async def test_share_checks_permission_and_expiry(db):
    api = Api()
    s = await linked(db, api)
    rows = await s.offer(ADMIN, ADMIN, [SentFile("video", "F1")], "cap", [10])
    token = rows[0][0][1].split(":", 1)[1]
    assert await s.share(token, 42) == (M.SHARE_NOT_ALLOWED, False)
    assert await s.share("nope", ADMIN) == (M.SHARE_EXPIRED, False)


def test_boss_gets_a_button_to_their_own_page():
    _, rows = settings_view({}, is_boss=True)
    assert ("👑 Boss", "boss:open") in rows[-1]


def test_boss_page_has_the_instagram_limit_and_todays_use():
    from pochi.bot.prefs import boss_view
    text, rows = boss_view(budget=40, used=12)
    assert "Boss settings" in text and "12 / 40" in text
    assert rows == [[("➖ 5", "igb:-5"), ("📸 40/day", "noop"), ("➕ 5", "igb:+5")],
                    [("🚀 Big files  ⚪", "big:ask")],
                    [("🧠 AI (experimental)  ⚪", "ai:toggle")],
                    [("🏴‍☠️ Torrents  👑 Boss only", "tor:toggle")], [("‹ Back", "set:home")]]
    _, rows = boss_view(budget=40, used=12, torrents_everyone=True)
    assert [("🏴‍☠️ Torrents  👥 Everyone", "tor:toggle")] in rows


def test_friends_never_see_the_boss_page():
    _, rows = settings_view({"tiktok_music": False, "delete_link": True, "spoiler": False})
    assert not any(cb.startswith(("igb:", "boss:", "daily:", "ai:")) for row in rows for _, cb in row)
    assert not any(cb.startswith("big:") for row in rows for _, cb in row)


async def test_an_albums_share_message_is_tidied_after_30_seconds(db):
    """Saved in the cleaner's list, so a restart doesn't leave it behind."""
    class C:
        later_calls = []

        async def later(self, chat_id, *ids, after=None):
            self.later_calls.append((chat_id, ids, after))
    api, c = Api(), C()
    s = Sharing(db, api, ADMIN, cleaner=c)
    await s.link(-100777, "Mango Vidz", by=ADMIN)
    assert await s.offer(ADMIN, ADMIN, [SentFile("photo", "A"), SentFile("photo", "B")], "cap", [10, 11]) == []
    assert c.later_calls == [(ADMIN, (99,), 30)]


# ---- a pop-up for every switch: what changed and what it means ----------------------------------------

def test_every_switch_state_has_a_popup_that_fits():
    from pochi.bot.prefs import popup
    cases = [("spoiler", "off"), ("spoiler", "always"), ("spoiler", "ask"), ("concierge", True),
             ("concierge", False)] + [(k, v) for k in ("tiktok_music", "delete_link", "milestones")
                                      for v in (True, False)]
    texts = set()
    for key, state in cases:
        text = popup(key, state)
        assert 20 < len(text) <= 200 and "\n" in text, (key, state)       # a title line, then what it means
        texts.add(text)
    assert len(texts) == len(cases)                                       # each one says something different
    assert "Blur button" in popup("spoiler", "ask") and "1 minute" in popup("spoiler", "ask")


def test_boss_switches_have_popups_too():
    from pochi.bot.prefs import popup
    for key, state in (("ai", True), ("ai", False), ("everyone", True), ("everyone", False)):
        assert 20 < len(popup(key, state)) <= 200


def test_the_torrents_switch_has_a_popup():
    from pochi.bot.prefs import popup
    on, off = popup("torrents", True), popup("torrents", False)
    assert "Everyone" in on and "magnet" in on.lower() and "Boss only" in off
    assert all(20 < len(p) <= 200 for p in (on, off))


def test_subtitle_language_button_and_popups():
    from pochi.bot.prefs import popup, settings_view
    _, rows = settings_view({"tiktok_music": False, "delete_link": True, "spoiler": False}, sub_lang="pt",
                            page="subs")
    assert [("💬 Language  🇧🇷 PT", "sublang:next")] in rows
    for lang in ("en", "es", "pt"):
        text = popup("sub_lang", lang)
        assert 20 < len(text) <= 200 and "Find subtitles" in text


def test_subtitle_style_button_and_popups():
    from pochi.bot.prefs import popup, settings_view
    _, rows = settings_view({"tiktok_music": False, "delete_link": True, "spoiler": False}, sub_style="attach",
                            page="subs")
    assert [("💬 Style  📎 File", "substyle:next")] in rows
    assert "📎" in popup("sub_style", "attach") and "🔥" in popup("sub_style", "burn")
    assert all(20 < len(popup("sub_style", s)) <= 200 for s in ("burn", "attach"))


@pytest.mark.anyio
async def test_subtitles_come_as_a_file_unless_you_choose_burned(tmp_path):
    from pochi.bot.prefs import Prefs
    from pochi.storage.db import Database
    db = await Database.open(tmp_path / "p.db")
    try:
        p = Prefs(db)
        assert await p.sub_style(1) == "attach"
        assert await p.next_sub_style(1) == "burn" and await p.sub_style(1) == "burn"
        assert await p.next_sub_style(1) == "attach"
    finally:
        await db.close()


async def test_tapping_share_twice_fast_posts_once(db):
    """📢 A double tap must not post the same video twice to the channel."""
    import asyncio
    api = Api()
    s = await linked(db, api)
    rows = await s.offer(ADMIN, ADMIN, [SentFile("video", "F1")], "cap", [10])
    token = rows[0][0][1].split(":", 1)[1]
    results = await asyncio.gather(s.share(token, ADMIN), s.share(token, ADMIN))
    assert sorted(ok for _, ok in results) == [False, True]
    assert len([c for c in api.calls if c[0] != "buttons"]) == 1


# ---- 🧹 Delete my link: delete · 🔗 tuck it in the caption · keep ---------------------------------------------

async def test_delete_my_link_has_three_modes_and_old_choices_carry_over(db):
    p = Prefs(db)
    assert await p.link_mode(5) == "delete"                         # the default, as before
    assert [await p.next_link_mode(5) for _ in range(3)] == ["caption", "keep", "delete"]
    await db.pref_set(6, "delete_link", "0")                        # someone who had switched it off
    assert await p.link_mode(6) == "keep"
    await db.pref_set(7, "delete_link", "1")
    assert await p.link_mode(7) == "delete"


def test_the_link_switch_shows_its_mode_and_explains_each():
    from pochi.bot.prefs import popup
    marks = [settings_view({}, page="dl", link=m)[1][1][0][0] for m in ("delete", "caption", "keep")]
    assert marks == ["🧹 Delete my link  🟢", "🧹 Delete my link  🔗", "🧹 Delete my link  ⚪"]
    assert "caption" in popup("delete_link", "caption") and "source" in popup("delete_link", "caption")
    assert len({popup("delete_link", m) for m in ("delete", "caption", "keep")}) == 3
