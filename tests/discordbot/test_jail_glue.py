"""🔒 Jail on a pretend Discord server (runs where discord.py is installed)."""
import random

import pytest

discord = pytest.importorskip("discord")

from pochi.discord.jail import JailStore                  # noqa: E402
from pochi.discord.jail_glue import Jail, jail_commands   # noqa: E402

pytestmark = pytest.mark.anyio


class Db:
    def __init__(self):
        self.kv = {}

    async def kv_get(self, k):
        return self.kv.get(k)

    async def kv_set(self, k, v):
        self.kv[k] = v


class Role:
    def __init__(self, rid, pos, managed=False, default=False):
        self.id, self.position, self.managed, self._default = rid, pos, managed, default
        self.mention = f"<@&{rid}>"

    def is_default(self):
        return self._default

    def __lt__(self, other):
        return self.position < other.position

    def __ge__(self, other):
        return self.position >= other.position


class Perms:
    def __init__(self, admin=False):
        self.administrator = admin


class Channel:
    def __init__(self, cid, name, category_id=None):
        self.id, self.name, self.category_id, self.perms, self.sent = cid, name, category_id, {}, []
        self.overwrites = {}

    @property
    def channels(self):   # for a category: what's inside it
        return [c for c in self.guild.channels if c.category_id == self.id]

    async def set_permissions(self, target, overwrite="unset", reason=None, **kw):
        self.perms[target.id] = None if overwrite is None else kw

    async def send(self, text, **kw):
        self.sent.append(text)


class Member:
    def __init__(self, mid, roles, admin=False, bot=False):
        self.id, self.roles, self.bot = mid, roles, bot
        self.guild_permissions = Perms(admin)
        self.mention = f"<@{mid}>"

    @property
    def top_role(self):
        return max(self.roles, key=lambda r: r.position)

    async def edit(self, roles, reason=None):
        self.roles = [self.guild.default_role] + [r for r in roles if not r.is_default()]


class Guild:
    def __init__(self):
        self.id, self.next = 1, 100
        self.default_role = Role(1, 0, default=True)
        self.roles = {1: self.default_role}
        self.me = Member(2, [self.default_role, self._role(50)])
        self.channels_by_id = {}
        for name in ("general", "memes"):
            self._channel(name)

    def _role(self, pos, **kw):
        self.next += 1
        r = Role(self.next, pos, **kw)
        self.roles[r.id] = r
        return r

    def _channel(self, name, category_id=None):
        self.next += 1
        ch = Channel(self.next, name, category_id)
        ch.guild = self
        self.channels_by_id[ch.id] = ch
        return ch

    @property
    def channels(self):
        return list(self.channels_by_id.values())

    def get_role(self, rid):
        return self.roles.get(rid)

    def get_channel(self, cid):
        return self.channels_by_id.get(cid)

    async def create_role(self, name, permissions, reason=None):
        return self._role(1)

    async def create_category(self, name, overwrites, reason=None):
        ch = self._channel(name)
        ch.overwrites = overwrites
        return ch

    async def create_text_channel(self, name, category, reason=None):
        return self._channel(name, category.id)

    async def create_voice_channel(self, name, category, reason=None):
        return self._channel(name, category.id)


class Response:
    async def defer(self, **kw):
        pass

    async def send_message(self, text, **kw):
        self.text = text


class Followup:
    def __init__(self):
        self.sent = []

    async def send(self, text, **kw):
        self.sent.append(text)


class Interaction:
    def __init__(self, guild, user_id=9):
        self.guild, self.user = guild, type("U", (), {"id": user_id})()
        self.response, self.followup = Response(), Followup()


def server():
    guild = Guild()
    vip = guild._role(10)
    booster = guild._role(5, managed=True)
    member = Member(7, [guild.default_role, vip, booster])
    member.guild = guild
    return guild, member, vip, booster


async def test_jail_hides_everything_opens_their_cell_and_saves_their_roles():
    guild, member, vip, booster = server()
    jail = Jail(JailStore(Db()), rng=random.Random(0))
    await jail.jail(Interaction(guild), member, "spam")
    gj = await jail.store.get(1)
    jailed = guild.get_role(gj.jailed_role)
    assert gj.saved_roles[7] == [vip.id]                         # the booster role isn't theirs to lose
    assert set(r.id for r in member.roles) == {1, jailed.id, booster.id}
    for name in ("general", "memes"):
        ch = next(c for c in guild.channels if c.name == name)
        assert ch.perms[jailed.id] == {"view_channel": False}
    cell = gj.cells[7]
    text = guild.get_channel(cell.text_id)
    assert text.name.endswith("-cell") and text.perms[7]["view_channel"] is True
    assert "spam" in text.sent[-1]


async def test_same_cell_next_time_and_release_gives_roles_back():
    guild, member, vip, booster = server()
    jail = Jail(JailStore(Db()), rng=random.Random(0))
    await jail.jail(Interaction(guild), member, None)
    first = (await jail.store.get(1)).cells[7]
    await jail.release(Interaction(guild), member)
    assert vip in member.roles and 7 not in (await jail.store.get(1)).saved_roles
    assert guild.get_channel(first.text_id).perms[7] is None     # can't see the cell any more
    await jail.jail(Interaction(guild), member, None)
    assert (await jail.store.get(1)).cells[7].text_id == first.text_id


async def test_admins_and_people_above_her_cant_be_jailed():
    guild, member, vip, booster = server()
    jail = Jail(JailStore(Db()))
    admin = Member(8, [guild.default_role], admin=True); admin.guild = guild
    i = Interaction(guild)
    await jail.jail(i, admin, None)
    assert "Admins" in i.followup.sent[-1]
    boss = Member(6, [guild.default_role, guild._role(60)]); boss.guild = guild
    await jail.jail(i, boss, None)
    assert "above mine" in i.followup.sent[-1]


async def test_new_channels_are_hidden_from_jailed_people():
    guild, member, vip, booster = server()
    jail = Jail(JailStore(Db()))
    await jail.jail(Interaction(guild), member, None)
    new = guild._channel("new-stuff")
    await jail.on_new_channel(new)
    gj = await jail.store.get(1)
    assert new.perms[gj.jailed_role] == {"view_channel": False}


def test_commands():
    names = {c.name for c in jail_commands(Jail(JailStore(Db())))}
    assert names == {"jail", "release", "jailmods"}


async def test_a_full_jail_opens_jail_2_with_the_same_permissions():
    """A Discord category holds 50 channels: 25 cells. The 26th person goes to '🔒 Jail 2'."""
    guild, member, vip, booster = server()
    jail = Jail(JailStore(Db()), rng=random.Random(0))
    for i in range(26):
        m = Member(1000 + i, [guild.default_role, vip]); m.guild = guild
        await jail.jail(Interaction(guild), m, None)
    gj = await jail.store.get(1)
    first, second = (guild.get_channel(c) for c in gj.categories())
    assert len(first.channels) == 50 and len(second.channels) == 2
    assert second.name == "🔒 Jail 2" and second.overwrites == first.overwrites
    new = guild._channel("later")
    await jail.on_new_channel(second)          # a jail category is never hidden from its own inmates
    assert gj.jailed_role not in second.perms
