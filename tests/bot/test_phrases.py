"""💬 /phrases: the boss chooses which of her lines Pochi uses, message by message (at least 3 stay on)."""
import pytest

from pochi.bot import phrases as P
from pochi.text import messages as M

pytestmark = pytest.mark.anyio


class Store:
    def __init__(self):
        self.kv = {}

    async def kv_get(self, k):
        return self.kv.get(k)

    async def kv_set(self, k, v):
        self.kv[k] = v


@pytest.fixture(autouse=True)
def fresh(monkeypatch):
    monkeypatch.setattr(M, "off", set())
    monkeypatch.setattr(M, "language", "es")


def test_the_menu_lists_her_messages_a_page_at_a_time():
    text, rows = P.home_view("pochi", "es", 0)
    assert "💬 Phrases" in text and "Pochi" in text and "🇪🇸" in text
    labels = [label for row in rows for label, _ in row]
    assert any("Thanks" in l for l in labels) or any("In line" in l for l in labels)
    assert ("Next ›", "pz:h:pochi:1") in [b for row in rows for b in row]
    assert any(data == "pz:v:normal" for row in rows for _, data in row)          # 🎩 the Concierge's lines too


async def test_switching_a_line_off_means_she_never_uses_it():
    db = Store()
    i = P.keys("pochi", "es").index("QUEUED")
    line = P.lines("pochi", "es", "QUEUED")[0]
    assert await P.toggle(db, "pochi", "es", i, 0) is None
    with M.speaking("pochi"):
        assert line not in M.pool("QUEUED")
        assert all(M.QUEUED != line for _ in range(30))
    text, rows = P.key_view("pochi", "es", i)
    assert "1. ⬜" in text and "2. ✅" in text
    assert await P.toggle(db, "pochi", "es", i, 0) is None                       # tap again: back on
    with M.speaking("pochi"):
        assert line in M.pool("QUEUED")


async def test_at_least_three_lines_stay_on():
    db = Store()
    i = P.keys("pochi", "es").index("THANKED")
    n = len(P.lines("pochi", "es", "THANKED"))
    for j in range(n - 3):
        assert await P.toggle(db, "pochi", "es", i, j) is None
    assert "at least 3" in await P.toggle(db, "pochi", "es", i, n - 1)
    with M.speaking("pochi"):
        assert len(M.pool("THANKED")) == 3


async def test_the_choices_survive_a_restart():
    db = Store()
    i = P.keys("pochi", "es").index("QUEUED")
    await P.toggle(db, "pochi", "es", i, 0)
    M.off.clear()
    await P.load(db)
    assert len(M.off) == 1


def test_an_english_line_switched_off_stays_on_in_spanish(monkeypatch):
    M.off.add(("pochi", "en", "QUEUED", "x"))
    with M.speaking("pochi"):
        assert len(M.pool("QUEUED")) >= 13


def test_the_everyday_messages_come_first():
    assert P.keys("pochi", "es")[:8] == ["THANKED", "QUEUED", "WORKING", "SENDING", "DOWNLOAD_FAILED", "NOT_FOUND",
                                         "TOO_BIG", "NO_LINK"]
