"""The Telegram side (aiogram) can't be installed everywhere these tests run. Where it can - on GitHub -
load every handler file so typos, bad imports and broken decorators are caught before reaching the Pi."""
import importlib

import pytest

pytest.importorskip("aiogram")

GLUE = ["vid_down.app", "vid_down.delivery.aiogram_api", "vid_down.bot.middleware",
        "vid_down.bot.routes_basic", "vid_down.bot.routes_admin", "vid_down.bot.routes_users",
        "vid_down.bot.routes_settings", "vid_down.bot.routes_media", "vid_down.bot.routes_links",
        "vid_down.bot.routes_big"]


@pytest.mark.parametrize("name", GLUE)
def test_telegram_code_loads(name):
    importlib.import_module(name)


@pytest.mark.parametrize("name", [g for g in GLUE if ".routes_" in g])
def test_every_router_has_handlers(name):
    router = importlib.import_module(name).router
    assert router.message.handlers or router.callback_query.handlers
