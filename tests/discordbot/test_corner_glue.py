"""🦆 The corner on a pretend Discord server (runs where discord.py is installed)."""
import random

import pytest

discord = pytest.importorskip("discord")

from pochi.discord.corner import CornerStore                     # noqa: E402
from pochi.discord.corner_glue import Corner, corner_commands    # noqa: E402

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

    def __hash__(self):
        return self.id

    def __eq__(self, other):
        return isinstance(other, Role) and other.id == self.id


class Perms:
    def __init__(self, admin=False):
        self.administrator = admin


class Msg:
    async def pin(self, reason=None):
        pass


class Thread:
    def __init__(self, tid, name, parent_id):
        self.id, self.name, self.parent_id = tid, name, parent_id
        self.archived = self.locked = False
        self.users, self.sent = set(), []
        self.mention = f"<#{tid}>"

    async def add_user(self, m):
        self.users.add(m.id)

    async def remove_user(self, m):
        self.users.discard(m.id)

    async def send(self, text, **kw):
        self.sent.append(text)

    async def edit(self, archived=None, locked=None, reason=None):
        self.archived, self.locked = archived, locked


class Channel:
    def __init__(self, guild, cid, name):
        self.guild, self.id, self.name, self.perms, self.sent = guild, cid, name, {}, []
        self.overwrites = None
        self.mention = f"<#{cid}>"

    async def set_permissions(self, target, overwrite="unset", reason=None, **kw):
        self.perms[target.id] = None if overwrite is None else kw

    async def edit(self, overwrites=None, reason=None):
        self.overwrites = overwrites

    async def send(self, text, **kw):
        self.sent.append(text)
        return Msg()

    async def create_thread(self, name, type, invitable, auto_archive_duration, reason=None):
        assert type == discord.ChannelType.private_thread and invitable is False
        t = Thread(self.guild._id(), name, self.id)
        self.guild.threads[t.id] = t
        return t


class Member:
    def __init__(self, guild, mid, roles, admin=False, bot=False):
        self.guild, self.id, self.roles, self.bot = guild, mid, roles, bot
        self.guild_permissions = Perms(admin)
        self.mention = f"<@{mid}>"

    @property
    def top_role(self):
        return max(self.roles, key=lambda r: r.position)

    async def edit(self, roles, reason=None):
        self.roles = [self.guild.default_role] + [r for r in roles if not r.is_default()]


class Guild:
    def __init__(self):
        self.id, self.n = 1, 100
        self.default_role = Role(1, 0, default=True)
        self.roles = {1: self.default_role}
        self.chans, self.threads = {}, {}
        self.me = Member(self, 2, [self.default_role, self.role(50)])
        self.general = self.channel("general")

    def _id(self):
        self.n += 1
        return self.n

    def role(self, pos, **kw):
        r = Role(self._id(), pos, **kw)
        self.roles[r.id] = r
        return r

    def channel(self, name):
        c = Channel(self, self._id(), name)
        self.chans[c.id] = c
        return c

    @property
    def channels(self):
        return list(self.chans.values())

    def get_role(self, rid):
        return self.roles.get(rid)

    def get_channel(self, cid):
        return self.chans.get(cid)

    def get_thread(self, tid):
        return self.threads.get(tid)

    async def fetch_channel(self, cid):
        return self.threads.get(cid) or self.chans.get(cid)

    async def create_role(self, name, permissions, reason=None):
        return self.role(1)

    async def create_text_channel(self, name, overwrites, reason=None):
        c = self.channel(name)
        c.overwrites = overwrites
        return c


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
    g = Guild()
    vip, booster = g.role(10), g.role(5, managed=True)
    m = Member(g, 7, [g.default_role, vip, booster])
    return g, m, vip, booster


def corner():
    return Corner(CornerStore(Db()), rng=random.Random(0), clock=lambda: 1_000_000)


async def test_sending_someone_builds_the_corner_opens_their_thread_and_saves_their_roles():
    g, m, vip, booster = server()
    c = corner()
    await c.send(Interaction(g), m, "spamming links")
    gc = await c.store.get(1)
    role = g.get_role(gc.role)
    assert g.general.perms[role.id] == {"view_channel": False}        # sees nothing else
    channel = g.get_channel(gc.channel)
    assert channel.name == "the-corner" and "corner" in channel.sent[0].lower()   # the pinned note
    spot = gc.spots[7]
    thread = g.threads[spot.thread_id]
    assert thread.name.endswith("'s Corner") and 7 in thread.users
    assert thread.sent[-1].startswith(f"{spot.emoji} **Case #1 for <@7>**") and "spamming links" in thread.sent[-1]
    assert gc.saved_roles[7] == [vip.id] and set(r.id for r in m.roles) == {1, role.id, booster.id}


async def test_release_closes_the_thread_as_a_record_and_next_time_reuses_it():
    g, m, vip, booster = server()
    c = corner()
    await c.send(Interaction(g), m, "spamming links")
    tid = (await c.store.get(1)).spots[7].thread_id
    await c.release(Interaction(g), m)
    t = g.threads[tid]
    assert vip in m.roles and t.archived and t.locked and 7 not in t.users
    await c.send(Interaction(g), m, "again, sorry")
    gc = await c.store.get(1)
    assert gc.spots[7].thread_id == tid and gc.spots[7].cases == 2
    assert not t.archived and t.sent[-1].startswith(f"{gc.spots[7].emoji} **Case #2")


async def test_a_deleted_corner_channel_is_rebuilt():
    g, m, vip, booster = server()
    c = corner()
    await c.send(Interaction(g), m, "spamming links")
    await c.release(Interaction(g), m)
    gc = await c.store.get(1)
    del g.chans[gc.channel]
    await c.send(Interaction(g), m, "again")
    again = await c.store.get(1)
    assert again.channel != gc.channel and g.get_channel(again.channel) is not None


async def test_setup_can_use_a_channel_the_admin_picks():
    g, m, vip, booster = server()
    c = corner()
    picked = g.channel("timeout")
    await c.setup(Interaction(g), picked)
    gc = await c.store.get(1)
    assert gc.channel == picked.id and picked.overwrites is not None


async def test_admins_and_people_above_her_cant_be_sent():
    g, m, vip, booster = server()
    c, i = corner(), Interaction(g)
    await c.send(i, Member(g, 8, [g.default_role], admin=True), "testing it")
    assert "Admins" in i.followup.sent[-1]
    await c.send(i, Member(g, 6, [g.default_role, g.role(60)]), "testing it")
    assert "above mine" in i.followup.sent[-1]


def test_commands():
    names = {cmd.name for cmd in corner_commands(corner())}
    assert names == {"cornersetup", "corner", "release", "cornermods"}
