"""🛠️ Discord moderation helpers: timeout lengths, who can't be acted on, warnings, DMs."""
import pytest

from pochi.discord.moderation import WARNINGS_FOR_CORNER, WarnStore, dm_text, timeout_seconds, why_not_act

pytestmark = pytest.mark.anyio


@pytest.mark.parametrize("text,seconds", [("10m", 600), ("1h", 3600), ("7d", 604800), ("28d", 2419200)])
def test_timeout_lengths(text, seconds):
    assert timeout_seconds(text) == seconds


@pytest.mark.parametrize("text", ["29d", "soon", "", "0m"])
def test_timeout_too_long_or_unreadable(text):
    assert timeout_seconds(text) is None


@pytest.mark.parametrize("kw,word", [(dict(is_self=True), "yourself"), (dict(is_bot=True), "bot"),
                                     (dict(is_admin=True), "admin"), (dict(above_me=True), "above")])
def test_who_cant_be_acted_on(kw, word):
    base = dict(is_self=False, is_bot=False, is_admin=False, above_me=False)
    base.update(kw)
    assert word in why_not_act(**base).lower()
    assert why_not_act(is_self=False, is_bot=False, is_admin=False, above_me=False) is None


def test_dms_say_what_and_why_never_who():
    text = dm_text("kick", "Cool Server", "too much drama")
    assert "kicked" in text and "Cool Server" in text and "too much drama" in text
    assert "<t:100:f>" in dm_text("timeout", "S", "chill", until=100)
    assert "banned" in dm_text("ban", "S", "x") and "warning" in dm_text("warn", "S", "x", count=2).lower()


class Db:
    def __init__(self):
        self.kv = {}

    async def kv_get(self, k):
        return self.kv.get(k)

    async def kv_set(self, k, v):
        self.kv[k] = v


async def test_warnings_count_and_every_third_one_is_flagged():
    store = WarnStore(Db())
    counts = [await store.add(1, 5, f"r{i}", mod_id=9, when=float(i)) for i in range(6)]
    assert counts == [1, 2, 3, 4, 5, 6] and WARNINGS_FOR_CORNER == 3
    items = await store.list(1, 5)
    assert [w["reason"] for w in items] == ["r0", "r1", "r2", "r3", "r4", "r5"] and items[0]["mod"] == 9
    assert await store.list(1, 6) == [] and await store.list(2, 5) == []
    await store.clear(1, 5)
    assert await store.list(1, 5) == []
