"""🎉 Giveaways on Discord, with pretend messages and members (runs where discord.py is installed)."""
import datetime as dt
import random

import pytest

discord = pytest.importorskip("discord")

from pochi.discord.giveaway_glue import Giveaways, giveaway_commands   # noqa: E402
from pochi.discord.giveaways import Giveaway, GiveawayStore            # noqa: E402

pytestmark = pytest.mark.anyio
NOW = 1_000_000.0


class Db:
    def __init__(self):
        self.kv = {}

    async def kv_get(self, k):
        return self.kv.get(k)

    async def kv_set(self, k, v):
        self.kv[k] = v


class User:
    def __init__(self, uid, bot=False):
        self.id, self.bot = uid, bot


class Role:
    def __init__(self, rid):
        self.id = rid


class Member(User):
    def __init__(self, uid, roles=(), days=30):
        super().__init__(uid)
        self.roles = [Role(r) for r in roles]
        self.joined_at = dt.datetime.fromtimestamp(NOW - days * 86400, dt.timezone.utc)


class Reaction:
    emoji = "🎉"

    def __init__(self, users):
        self._users = users

    def users(self, limit=None):
        async def gen():
            for u in self._users:
                yield u
        return gen()


class Guild:
    def __init__(self, members):
        self.members = {m.id: m for m in members}

    def get_member(self, uid):
        return self.members.get(uid)

    async def fetch_member(self, uid):
        raise discord.NotFound(type("R", (), {"status": 404, "reason": "x"})(), "gone")


class Message:
    def __init__(self, users, members):
        self.reactions, self.guild, self.edits = [Reaction(users)], Guild(members), []

    async def edit(self, **kw):
        self.edits.append(kw)


class Channel:
    def __init__(self, message):
        self.message, self.sent = message, []

    async def fetch_message(self, mid):
        return self.message

    async def send(self, text, **kw):
        self.sent.append((text, kw))


class Client:
    def __init__(self, channel):
        self.channel = channel

    def get_channel(self, cid):
        return self.channel


def setup(users, members, **kw):
    gw = Giveaways(GiveawayStore(Db()), clock=lambda: NOW, rng=random.Random(3))
    channel = Channel(Message(users, members))
    gw.client = Client(channel)
    g = Giveaway(id="g1", guild_id=1, channel_id=2, message_id=3, host_id=10, prize="Robux", winners=1,
                 ends_at=NOW, **kw)
    return gw, channel, g


async def test_a_draw_picks_a_valid_entry_announces_and_saves():
    users = [User(10), User(11, bot=True), User(12), User(13)]
    members = [Member(12, roles=(5,)), Member(13, roles=())]
    gw, channel, g = setup(users, members, role_id=5)
    assert await gw.draw(g) == [12]
    text, kw = channel.sent[-1]
    assert text == "🎉 <@12> won **Robux**! Hosted by <@10>" and kw["allowed_mentions"].everyone is False
    assert "Ended" in channel.message.edits[-1]["content"]
    saved = await gw.store.get("g1")
    assert saved.status == "ended" and saved.winner_ids == [12]
    assert await gw.store.due(NOW + 100) == []   # never drawn twice


async def test_a_reroll_never_picks_the_same_winner():
    gw, channel, g = setup([User(12), User(13)], [])
    first = await gw.draw(g)
    second = await gw.draw(await gw.store.get("g1"), reroll=True)
    assert first and second and set(first).isdisjoint(second)
    assert channel.sent[-1][0].startswith("🔄 New draw:")


async def test_members_who_left_cant_win():
    gw, channel, g = setup([User(12)], [], min_days=1)   # not in the server any more
    assert await gw.draw(g) == [] and "No valid entries" in channel.sent[-1][0]


def test_the_commands_are_one_group_for_admins_until_roles_are_allowed():
    group = giveaway_commands(Giveaways(GiveawayStore(Db())))
    assert group.name == "giveaway" and {c.name for c in group.commands} == {"start", "end", "reroll", "cancel"}
    assert group.default_permissions.manage_guild and group.guild_only
