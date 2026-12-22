"""🧼 Vibes: three ready-made setups over the existing settings (stored values unchanged)."""
import pytest

from pochi.bot.prefs import Prefs
from pochi.bot.vibes import VIBES, apply_vibe, current_vibe, vibe_of
from pochi.storage.db import Database

pytestmark = pytest.mark.anyio


@pytest.fixture
async def db(tmp_path):
    d = await Database.open(tmp_path / "v.db")
    yield d
    await d.close()


def test_each_vibe_is_recognised_and_anything_else_is_custom():
    assert vibe_of("delete", "off", False) == "clean"
    assert vibe_of("caption", "off", True) == "collector"
    assert vibe_of("delete", "always", False) == "private"
    assert vibe_of("delete", "ask", False) == "custom"          # blur per video isn't a vibe
    assert vibe_of("keep", "off", False) == "custom"
    assert set(VIBES) == {"clean", "collector", "private"}


async def test_new_people_are_clean_and_old_off_switch_is_custom(db):
    p = Prefs(db)
    assert await current_vibe(p, 5) == "clean"
    await db.pref_set(6, "delete_link", "0")                     # someone who switched 🧹 off long ago
    assert await current_vibe(p, 6) == "custom"


async def test_applying_a_vibe_sets_only_its_three_settings(db):
    p = Prefs(db)
    await p.next_sub_style(5)
    await p.set_flag(5, "milestones", False)
    await apply_vibe(p, 5, "private")
    assert (await p.link_mode(5), await p.spoiler_mode(5), await p.get(5, "tiktok_music")) == \
        ("delete", "always", False)
    assert await p.sub_style(5) == "burn" and await p.get(5, "milestones") is False
    await p.next_spoiler(5)                                      # always → ask (per video)
    await apply_vibe(p, 5, "clean")
    assert await p.spoiler_mode(5) == "off" and await current_vibe(p, 5) == "clean"
    await apply_vibe(p, 5, "collector")
    assert await current_vibe(p, 5) == "collector" and await p.link_mode(5) == "caption"


async def test_the_setters_store_the_same_values_as_before(db):
    p = Prefs(db)
    await p.set_link_mode(5, "keep")
    await p.set_spoiler(5, "ask")
    await p.set_flag(5, "tiktok_music", True)
    assert (await db.pref_get(5, "delete_link"), await db.pref_get(5, "spoiler"),
            await db.pref_get(5, "tiktok_music")) == ("0", "ask", "1")
