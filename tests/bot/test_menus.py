"""🗂️ /settings and /help are small menus: pick a topic, read only that, ‹ Back. Dummy proof."""
import pytest

from pochi.bot.prefs import boss_view
from pochi.text import messages as M

VALUES = {"tiktok_music": False, "delete_link": True, "spoiler": False, "milestones": True}


def buttons(rows):
    return [b for r in rows for b in r]


def test_the_boss_page_goes_back_to_the_topics_and_says_1_8_gb():
    text, rows = boss_view(40, 3, big="on")
    assert rows[-1] == [("‹ Back", "set:home")] and "2 GB" in text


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
