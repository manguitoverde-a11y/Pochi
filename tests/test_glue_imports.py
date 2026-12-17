"""The Telegram side (aiogram) can't be installed everywhere these tests run. Where it can - on GitHub -
load every handler file so typos, bad imports and broken decorators are caught before reaching the Pi."""
import importlib

import pytest

pytest.importorskip("aiogram")

GLUE = ["pochi.app", "pochi.delivery.aiogram_api", "pochi.bot.middleware",
        "pochi.bot.routes_basic", "pochi.bot.routes_admin", "pochi.bot.routes_users",
        "pochi.bot.routes_settings", "pochi.bot.routes_media", "pochi.bot.routes_links",
        "pochi.bot.routes_big", "pochi.bot.routes_inline"]


@pytest.mark.parametrize("name", GLUE)
def test_telegram_code_loads(name):
    importlib.import_module(name)


@pytest.mark.parametrize("name", [g for g in GLUE if ".routes_" in g])
def test_every_router_has_handlers(name):
    router = importlib.import_module(name).router
    assert router.message.handlers or router.callback_query.handlers


def test_blurred_media_is_built_in_one_go():
    """🕵️‍♀️ aiogram's media objects are frozen: the blur has to be set when they're made, not after."""
    pytest.importorskip("aiogram")
    from pochi.delivery.aiogram_api import _media
    assert _media("photo", "F1", "cap", "HTML", spoiler=True).has_spoiler is True
    assert _media("video", "F1", None, None, spoiler=False).has_spoiler is False
    assert not getattr(_media("document", "F1", None, None, spoiler=True), "has_spoiler", False)


def test_profile_picture_types_exist():
    """🖼️ /pfp needs aiogram's profile photo types (Bot API 9+)."""
    pytest.importorskip("aiogram")
    from aiogram.types import InputProfilePhotoAnimated, InputProfilePhotoStatic  # noqa: F401
    from aiogram import Bot
    assert hasattr(Bot, "set_my_profile_photo")


def test_videos_carry_their_length_size_and_preview(tmp_path):
    """No more 0:00 and black boxes: the details go with the upload, in a group too."""
    pytest.importorskip("aiogram")
    from pochi.core.models import MediaItem
    from pochi.delivery.aiogram_api import _media
    thumb = tmp_path / "v.thumb.jpg"
    thumb.write_bytes(b"jpg")
    item = MediaItem(tmp_path / "v.mp4", "video", duration=9, width=720, height=1280, thumb=thumb)
    m = _media("video", "F1", None, None, item=item)
    assert (m.duration, m.width, m.height, m.supports_streaming) == (9, 720, 1280, True)
    assert m.thumbnail is not None


def test_magnets_never_reach_the_normal_link_line():
    """🏴‍☠️ A magnet isn't a web link: only the torrent watcher handles it (boss only)."""
    from pochi.seedr import find_magnets
    from pochi.text.urls import extract_urls
    magnet = "magnet:?xt=urn:btih:" + "a" * 40 + "&dn=x&tr=https%3A%2F%2Ftracker.example%2Fannounce"
    assert find_magnets(magnet) == [magnet]
    assert all("tracker" not in u for u in extract_urls(magnet, []))


@pytest.mark.anyio
async def test_tapping_whatsapp_takes_the_button_off():
    """📱 WhatsApp? is read once: after the pop-up, the button goes (via the 🔘 board)."""
    from types import SimpleNamespace
    from pochi.bot.routes_links import whatsapp_info
    seen = []

    class Board:
        async def tapped(self, message, data):
            seen.append((message, data))

    class Cb:
        data, message = "wa:info", "MSG"

        async def answer(self, *a, **k):
            seen.append("answered")
    await whatsapp_info(Cb(), SimpleNamespace(buttons=Board()))
    assert seen == ["answered", ("MSG", "wa:info")]
