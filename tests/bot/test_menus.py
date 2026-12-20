"""🗂️ /settings and /help are small menus: pick a topic, read only that, ‹ Back. Dummy proof."""
import pytest

from pochi.bot.prefs import boss_view, settings_view
from pochi.text import messages as M

VALUES = {"tiktok_music": False, "delete_link": True, "spoiler": False, "milestones": True}


def buttons(rows):
    return [b for r in rows for b in r]


def test_settings_opens_on_topics_not_switches():
    text, rows = settings_view(VALUES)
    assert text.startswith("⚙️ Your settings") and len(text.splitlines()) <= 3
    assert [d for _, d in buttons(rows)] == ["set:dl", "set:subs", "set:me"]
    _, rows = settings_view(VALUES, is_boss=True)
    assert ("👑 Boss", "boss:open") in buttons(rows)


def test_each_settings_page_has_only_its_switches_and_a_way_back():
    _, dl = settings_view(VALUES, page="dl")
    assert dl == [[("🎵 TikTok music  ⚪", "pref:tiktok_music")], [("🧹 Delete my link  🟢", "pref:delete_link")],
                  [("🌫️ Spoiler blur  ⚪", "pref:spoiler")], [("‹ Back", "set:home")]]
    _, subs = settings_view(VALUES, page="subs", sub_lang="pt", sub_style="burn")
    assert subs == [[("💬 Language  🇧🇷 PT", "sublang:next")], [("💬 Style  🔥 Burned in", "substyle:next")],
                    [("‹ Back", "set:home")]]
    _, me = settings_view(VALUES, page="me", persona="normal")
    assert me == [[("🎩 Concierge  🟢", "persona:next")], [("🏷️ Use my name  🟢", "pref:use_name")],
                  [("🎉 Milestones  🟢", "pref:milestones")], [("‹ Back", "set:home")]]


@pytest.mark.parametrize("page", ["home", "dl", "subs", "me"])
def test_settings_pages_are_short(page):
    text, _ = settings_view(VALUES, page=page)
    assert len(text.splitlines()) <= 5 and all(len(line) <= 60 for line in text.splitlines())


def test_friends_never_get_a_boss_button_anywhere():
    for page in ("home", "dl", "subs", "me"):
        _, rows = settings_view(VALUES, page=page)
        assert not any(d.startswith("boss:") for _, d in buttons(rows))


def test_the_boss_page_goes_back_to_the_topics_and_says_1_8_gb():
    text, rows = boss_view(40, 3, big="on")
    assert rows[-1] == [("‹ Back", "set:home")] and "1.8 GB" in text


@pytest.mark.parametrize("persona", ["pochi", "normal"])
def test_help_opens_on_topics(persona):
    with M.speaking(persona):
        text, rows = M.help_view(is_admin=False)
        assert len(text.splitlines()) <= 4
        assert [d for _, d in buttons(rows)] == ["help:links", "help:edit", "help:subs", "help:torrents", "help:you"]
        _, rows = M.help_view(is_admin=True)
        assert "help:boss" in [d for _, d in buttons(rows)]


@pytest.mark.parametrize("persona", ["pochi", "normal"])
@pytest.mark.parametrize("page", ["links", "edit", "subs", "torrents", "you", "boss", "people", "upkeep", "looks"])
def test_every_help_page_is_short_with_a_way_back(persona, page):
    with M.speaking(persona):
        text, rows = M.help_view(is_admin=True, page=page)
    assert 2 <= len(text.splitlines()) <= 8, text
    back = "help:boss" if page in ("people", "upkeep", "looks") else "help:home"
    assert rows[-1] == [("‹ Back", back)]


@pytest.mark.parametrize("persona", ["pochi", "normal"])
def test_friends_cant_open_boss_help(persona):
    with M.speaking(persona):
        assert M.help_view(is_admin=False, page="upkeep") == M.help_view(is_admin=False)


@pytest.mark.parametrize("persona", ["pochi", "normal"])
def test_the_concierge_never_shouts_or_wiggles(persona):
    if persona != "normal":
        return
    with M.speaking(persona):
        for page in ("home", "links", "edit", "subs", "torrents", "you", "boss", "people", "upkeep", "looks"):
            text, _ = M.help_view(is_admin=True, page=page)
            assert "!" not in text and "~" not in text, page
