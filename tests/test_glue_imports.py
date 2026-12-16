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
