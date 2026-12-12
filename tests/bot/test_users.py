"""Admin adds/removes allowed users from Telegram; the list lives in the database."""
import pytest

from helpers import settings
from vid_down.text import pochi
from vid_down.bot.users import AccessList, add_user, format_users, remove_user
from vid_down.delivery.telegram import PermanentSendError
from vid_down.storage.db import Database

pytestmark = pytest.mark.anyio
ADMIN = 1


@pytest.fixture
async def db(tmp_path):
    d = await Database.open(tmp_path / "u.db")
    yield d
    await d.close()


class Api:
    def __init__(self, fail=False):
        self.sent, self.fail = [], fail

    async def send_text(self, chat_id, text, reply_to=None):
        if self.fail:
            raise PermanentSendError("Forbidden: bot can't initiate conversation with a user")
        self.sent.append((chat_id, text))
        return 1


async def access(db, **over):
    a = AccessList(settings(allowed_user_ids="7", **over), db)
    await a.load()
    return a


async def test_config_users_and_admin_are_allowed(db):
    a = await access(db)
    assert a.is_allowed(ADMIN) and a.is_allowed(7) and not a.is_allowed(42) and not a.is_allowed(None)


async def test_add_user_allows_persists_and_welcomes(db, tmp_path):
    a, api = await access(db), Api()
    reply = await add_user(a, api, ADMIN, 42, "Ana Lopez")
    assert a.is_allowed(42) and reply == "✅ Ana Lopez can now use the bot. I sent them a welcome message."
    assert api.sent == [(42, pochi.WELCOME[0])]
    again = await access(db)                       # survives a restart
    assert again.is_allowed(42)


async def test_welcome_blocked_tells_admin_what_to_do(db):
    a = await access(db)
    reply = await add_user(a, Api(fail=True), ADMIN, 42, "Ana")
    assert a.is_allowed(42) and "press Start" in reply


async def test_adding_twice(db):
    a, api = await access(db), Api()
    await add_user(a, api, ADMIN, 42, "Ana")
    assert await add_user(a, api, ADMIN, 42, "Ana") == "Ana can already use the bot."
    assert len(api.sent) == 1
    assert await add_user(a, api, ADMIN, 7, "Config friend") == "Config friend can already use the bot."


async def test_cannot_add_a_bot_or_yourself(db):
    a = await access(db)
    assert "already" in await add_user(a, Api(), ADMIN, ADMIN, "Me")


async def test_remove_user(db):
    a = await access(db)
    await add_user(a, Api(), ADMIN, 42, "Ana")
    assert await remove_user(a, 42, "Ana") == "🚫 Ana can no longer use the bot."
    assert not a.is_allowed(42) and not (await access(db)).is_allowed(42)
    assert await remove_user(a, 42, "Ana") == "Ana wasn't on the list."


async def test_config_users_and_admin_cannot_be_removed_here(db):
    a = await access(db)
    assert "config file" in await remove_user(a, 7, "Config friend") and a.is_allowed(7)
    assert "admin" in await remove_user(a, ADMIN, "Me") and a.is_allowed(ADMIN)


async def test_format_users(db):
    a = await access(db)
    await add_user(a, Api(), ADMIN, 42, "Ana Lopez")
    text = format_users(a)
    assert "Admin: 1" in text and "Ana Lopez (42)" in text and "7 (from the config file)" in text


async def test_welcome_uses_the_new_persons_personality_not_the_admins(db):
    from vid_down.bot.prefs import Prefs
    from vid_down.text import messages as M, normal
    await Prefs(db).next_persona(43)                  # 43 picked Normal before (re-added later)
    a, api = await access(db), Api()
    with M.speaking("normal"):                        # the admin uses Normal; 42 is new
        await add_user(a, api, ADMIN, 42, "Ana", prefs=Prefs(db))
        await add_user(a, api, ADMIN, 43, "Beto", prefs=Prefs(db))
    with M.speaking("pochi"):
        await add_user(a, api, ADMIN, 44, "Caro")
    assert api.sent == [(42, pochi.WELCOME[0]), (43, normal.WELCOME), (44, pochi.WELCOME[0])]
