"""⚙️ The settings screen (a Telegram Mini App hosted on GitHub Pages). The page holds no data: Pochi puts the
person's current settings into its link, and Save sends the new ones back as a Telegram message."""
import base64
import json

import pytest

from pochi.bot.prefs import Prefs
from pochi.bot.webapp import apply_mine, link, parse_save, state_for
from pochi.storage.db import Database

pytestmark = pytest.mark.anyio


@pytest.fixture
async def db(tmp_path):
    d = await Database.open(tmp_path / "w.db")
    yield d
    await d.close()


def decode(url):
    s = url.split("?s=", 1)[1]
    return json.loads(base64.urlsafe_b64decode(s + "=" * (-len(s) % 4)))


async def test_the_link_carries_their_settings_and_only_the_boss_gets_the_boss_part(db):
    p = Prefs(db)
    await p.next_spoiler(5)                                  # always
    mine = await state_for(p, 5)
    assert mine == {"spoiler": "always", "concierge": False, "tiktok_music": False, "delete_link": True,
                    "milestones": True}
    url = link("https://x.github.io/Pochi/", mine)
    assert url.startswith("https://x.github.io/Pochi/?s=") and decode(url) == {"mine": mine}
    boss = {"ig_budget": 40, "ig_used": 12, "big": "off", "ai": "on", "model": "qwen2.5:1.5b", "temp": 52,
            "cpu": 18, "queue": 0}
    assert decode(link("https://x/", mine, boss)) == {"mine": mine, "boss": boss}
    assert "\n" not in url and len(url) < 1024


def test_a_save_is_checked_before_anything_changes():
    good = {"v": 1, "mine": {"spoiler": "ask", "concierge": True, "tiktok_music": False, "delete_link": True,
                             "milestones": False},
            "boss": {"ig_budget": 45, "big": True, "ai": False}}
    assert parse_save(json.dumps(good)) == good
    for bad in ("not json", "[]", json.dumps({"v": 1, "mine": {"spoiler": "sometimes"}}),
                json.dumps({"v": 1, "mine": {"concierge": "yes"}}),
                json.dumps({"v": 1, "boss": {"ig_budget": 9999}}),
                json.dumps({"v": 1, "mine": {"admin": True}})):
        with pytest.raises(ValueError):
            parse_save(bad)


def test_a_partial_save_only_touches_what_it_names():
    assert parse_save(json.dumps({"v": 1, "mine": {"concierge": True}})) == {"v": 1, "mine": {"concierge": True}}


async def test_applying_their_part(db):
    p = Prefs(db)
    changed = await apply_mine(p, 5, {"spoiler": "ask", "concierge": True, "tiktok_music": True,
                                      "delete_link": False, "milestones": True})
    assert await p.spoiler_mode(5) == "ask" and await p.persona(5) == "normal"
    assert await p.get(5, "tiktok_music") is True and await p.get(5, "delete_link") is False
    assert set(changed) == {"spoiler", "concierge", "tiktok_music", "delete_link"}   # milestones was already on
    assert await apply_mine(p, 5, {"concierge": False}) == ["concierge"] and await p.persona(5) == "pochi"


def test_the_page_exists_and_talks_to_telegram():
    from pathlib import Path
    html = (Path(__file__).parent.parent / "webapp/index.html").read_text()
    assert "telegram-web-app.js" in html and "sendData" in html and "MainButton" in html
    for key in ("spoiler", "concierge", "tiktok_music", "delete_link", "milestones", "ig_budget"):
        assert key in html
    wf = (Path(__file__).parent.parent / ".github/workflows/pages.yml").read_text()
    assert "path: webapp" in wf and "deploy-pages" in wf
