"""👋 Welcome, raid guard and corner rejoins on pretend members (runs where discord.py is installed)."""
import random

import pytest

discord = pytest.importorskip("discord")

from pochi.discord.client import _intents                     # noqa: E402
from pochi.discord.members import RaidWatch                   # noqa: E402
from pochi.discord.members_glue import Members, members_commands   # noqa: E402
from pochi.discord.modlog import SettingsStore                # noqa: E402

pytestmark = pytest.mark.anyio


class Db:
    def __init__(self):
        self.kv = {}

    async def kv_get(self, k):
        return self.kv.get(k)

    async def kv_set(self, k, v):
        self.kv[k] = v


class Channel:
    def __init__(self):
        self.sent = []

    async def send(self, text, **kw):
        self.sent.append(text)


class Guild:
    def __init__(self):
        self.id, self.name, self.welcome, self.edits = 1, "Cool Server", Channel(), []

    def get_channel(self, cid):
        return self.welcome if cid == 50 else None

    async def edit(self, **kw):
        self.edits.append(kw)


class Member:
    def __init__(self, guild, mid, bot=False):
        self.guild, self.id, self.bot = guild, mid, bot


class Logger:
    def __init__(self):
        self.lines = []

    async def private(self, guild, text):
        self.lines.append(text)


class Corner:
    def __init__(self):
        self.back = []

    async def rejoined(self, member):
        self.back.append(member.id)


async def setup(limit=10):
    settings = SettingsStore(Db())
    await settings.set(1, "welcome", 50)
    await settings.set(1, "rules", 77)
    t = [0.0]
    m = Members(settings, Logger(), corner=Corner(), watch=RaidWatch(limit=limit, window=60),
                clock=lambda: t[0], rng=random.Random(0))
    return m, Guild(), t


async def test_newcomers_are_welcomed_and_corner_escapees_go_back():
    m, g, _ = await setup()
    await m.on_join(Member(g, 5))
    assert "<@5>" in g.welcome.sent[-1] and "<#77>" in g.welcome.sent[-1] and m.corner.back == [5]


async def test_bots_arent_welcomed():
    m, g, _ = await setup()
    await m.on_join(Member(g, 6, bot=True))
    assert g.welcome.sent == []


async def test_a_raid_pauses_invites_and_alerts_the_private_log():
    m, g, t = await setup(limit=3)
    for i in range(3):
        t[0] = float(i)
        await m.on_join(Member(g, 100 + i))
    assert g.edits == [{"invites_disabled": True, "reason": "Pochi raid guard"}]
    assert "Raid guard" in m.logger.lines[-1]


def test_members_switch_is_asked_for_but_can_be_dropped():
    assert _intents(True).members and not _intents(False).members and _intents(False).message_content


def test_commands():
    assert {c.name for c in members_commands(Members(SettingsStore(Db()), Logger()))} == {"welcome", "raid"}
