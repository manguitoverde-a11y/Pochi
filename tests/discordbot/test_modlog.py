"""📋 Discord mod logs: public says what happened (never who did it), private adds the moderator and details."""
import pytest

from pochi.discord.modlog import Action, SettingsStore, defang, private_text, public_text

pytestmark = pytest.mark.anyio


@pytest.mark.parametrize("action,text", [
    (Action("corner", 5, "spam", mod_id=9), "🦆 <@5> went to the corner. **Reason:** spam"),
    (Action("release", 5, mod_id=9), "🔓 <@5> is out of the corner."),
    (Action("kick", 5, "too much drama", mod_id=9), "👢 <@5> was kicked. **Reason:** too much drama"),
    (Action("ban", 5, "raid", mod_id=9), "🔨 <@5> was banned. **Reason:** raid"),
    (Action("timeout", 5, "chill", mod_id=9, until=1_000_000), "⏳ <@5> is timed out until <t:1000000:f>. **Reason:** chill"),
    (Action("untimeout", 5, mod_id=9), "⏳ <@5>'s timeout was lifted."),
    (Action("warn", 5, "rude", mod_id=9, count=2), "⚠️ <@5> was warned (warning 2). **Reason:** rude"),
    (Action("scam", 5, mod_id=None), "🛡️ <@5> went to the corner: their account seems compromised (scam links deleted)."),
])
def test_public_lines_never_name_the_moderator(action, text):
    assert public_text(action) == text and "<@9>" not in public_text(action)


def test_private_lines_add_who_did_it_and_details():
    text = private_text(Action("kick", 5, "drama", mod_id=9, extra="DM sent"))
    assert text.startswith("👢 <@5> was kicked. **Reason:** drama") and "by <@9>" in text and "DM sent" in text
    assert "automatic" in private_text(Action("scam", 5, mod_id=None, extra="dlscord-gift[.]com"))


def test_private_only_kinds_have_no_public_line():
    assert public_text(Action("purge", 5, mod_id=9, count=20)) is None
    assert "20" in private_text(Action("purge", 5, mod_id=9, count=20))


def test_reasons_cant_ping_or_format():
    assert "@\u200beveryone" in public_text(Action("kick", 5, "@everyone **x**", mod_id=9))


def test_defang():
    assert defang("dlscord-gift.com") == "dlscord-gift[.]com"


class Db:
    def __init__(self):
        self.kv = {}

    async def kv_get(self, k):
        return self.kv.get(k)

    async def kv_set(self, k, v):
        self.kv[k] = v


async def test_settings_per_server():
    db = Db()
    s = SettingsStore(db)
    await s.set(1, "private", 100)
    await s.set(1, "public", 101)
    await s.set(2, "private", 200)
    assert await SettingsStore(db).get(1) == {"private": 100, "public": 101}
    await s.set(1, "public", None)
    assert await s.get(1) == {"private": 100}
