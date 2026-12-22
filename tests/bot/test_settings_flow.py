"""🗂️ What each /settings tap does (the aiogram routes only pass the tap in and show the result)."""
import pytest

from pochi.bot.prefs import Prefs
from pochi.bot.settings_flow import screen
from pochi.storage.db import Database

pytestmark = pytest.mark.anyio


@pytest.fixture
async def p(tmp_path):
    d = await Database.open(tmp_path / "s.db")
    yield Prefs(d)
    await d.close()


async def test_settings_opens_on_the_vibes(p):
    text, rows = await screen(p, 5, "set:home", is_boss=False)
    assert text.startswith("⚙️") and rows[0][0] == ("✅ 🧼 Clean (the usual)", "vibe:clean")


async def test_tapping_a_vibe_sets_it_and_says_so(p):
    text, rows = await screen(p, 5, "vibe:private", is_boss=False)
    assert text.startswith("🕵️ Private it is") and await p.spoiler_mode(5) == "always"
    assert rows[2][0][0] == "✅ 🕵️ Private"


async def test_an_answer_is_saved_and_shown_above_its_question(p):
    text, rows = await screen(p, 5, "a:link:caption", is_boss=False)
    assert await p.link_mode(5) == "caption"
    assert text.startswith("✅ Saved: Delete it, but put it in the caption") and "what should I do" in text
    assert rows[1][0][0] == "✅ Delete it, but put it in the caption"


async def test_every_answer_is_stored(p):
    for data in ("a:spoiler:ask", "a:music:on", "a:lang:pt", "a:sstyle:burn", "a:style:normal", "a:name:off",
                 "a:milestones:off"):
        await screen(p, 5, data, is_boss=False)
    assert (await p.spoiler_mode(5), await p.get(5, "tiktok_music"), await p.sub_lang(5), await p.sub_style(5),
            await p.persona(5), await p.get(5, "use_name"), await p.get(5, "milestones")) == \
        ("ask", True, "pt", "burn", "normal", False, False)
    text, _ = await screen(p, 5, "set:home", is_boss=False)
    assert "🛠️ Custom" in text


async def test_old_buttons_from_before_the_update_show_the_new_home(p):
    for old in ("pref:spoiler", "persona:next", "sublang:next", "substyle:next", "set:dl", "boss:back",
                "a:link:nonsense", "q:nope"):
        text, rows = await screen(p, 5, old, is_boss=False)
        assert text.startswith("⚙️"), old
    assert await p.spoiler_mode(5) == "off"                     # an old tap changes nothing
