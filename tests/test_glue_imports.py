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
