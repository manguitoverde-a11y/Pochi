"""🛠️ Kick, ban, timeout, warn, purge on pretend members (runs where discord.py is installed)."""
import pytest

discord = pytest.importorskip("discord")

from pochi.discord.mod_glue import Moderation, mod_commands   # noqa: E402
from pochi.discord.moderation import WarnStore                # noqa: E402

pytestmark = pytest.mark.anyio


class Db:
    def __init__(self):
        self.kv = {}

    async def kv_get(self, k):
        return self.kv.get(k)

    async def kv_set(self, k, v):
        self.kv[k] = v


class Role:
    def __init__(self, pos):
        self.position = pos

    def __ge__(self, o):
        return self.position >= o.position


class Member:
    def __init__(self, mid, pos=1, admin=False, dms=True):
        self.id, self.bot, self.mention = mid, False, f"<@{mid}>"
        self.top_role = Role(pos)
        self.guild_permissions = type("P", (), {"administrator": admin})()
        self.dms, self.events = dms, []

    async def send(self, text, **kw):
        if not self.dms:
            raise discord.HTTPException(type("R", (), {"status": 403, "reason": "x"})(), "closed")
        self.events.append(("dm", text))

    async def kick(self, reason=None):
        self.events.append(("kick", reason))

    async def timeout(self, length, reason=None):
        self.events.append(("timeout", length))


class Msg:
    def __init__(self, mid, author):
        self.id, self.author = mid, type("A", (), {"id": author})()


class Channel:
    def __init__(self, msgs):
        self.msgs = msgs

    async def purge(self, limit, check, reason=None):
        return [m for m in self.msgs if check(m)]


class Logger:
    def __init__(self):
        self.actions, self.quieted = [], []

    async def action(self, guild, a):
        self.actions.append(a)

    async def private(self, guild, text):
        pass

    def quiet(self, ids):
        self.quieted += list(ids)


class Corner:
    def __init__(self):
        self.sent = []

    async def put(self, guild, member, reason, mod_id, note=None):
        self.sent.append((member.id, reason, mod_id))
        return None, None, None


class Followup:
    def __init__(self):
        self.sent = []

    async def send(self, text, **kw):
        self.sent.append(text)


class Response:
    async def defer(self, **kw):
        pass

    async def send_message(self, text, **kw):
        self.text = text


class Interaction:
    def __init__(self, channel=None):
        self.user = type("U", (), {"id": 9})()
        self.guild = type("G", (), {"id": 1, "name": "Cool Server", "me": Member(2, pos=50)})()
        self.channel, self.response, self.followup = channel, Response(), Followup()


def mod():
    return Moderation(WarnStore(Db()), Logger(), corner=Corner(), clock=lambda: 1000.0)


async def test_kick_dms_first_and_logs_without_naming_the_mod_publicly():
    m, target = mod(), Member(5)
    await m.kick(Interaction(), target, "too much drama")
    assert target.events[0][0] == "dm" and "too much drama" in target.events[0][1]
    assert target.events[1] == ("kick", "too much drama")
    a = m.logger.actions[-1]
    assert (a.kind, a.target_id, a.mod_id, a.extra) == ("kick", 5, 9, "DM sent")


async def test_closed_dms_dont_stop_the_kick():
    m, target = mod(), Member(5, dms=False)
    await m.kick(Interaction(), target, "drama")
    assert target.events == [("kick", "drama")] and m.logger.actions[-1].extra == "DM closed"


async def test_admins_and_higher_roles_are_refused():
    m, i = mod(), Interaction()
    await m.kick(i, Member(5, admin=True), "x x x")
    await m.kick(i, Member(6, pos=60), "x x x")
    assert "admins" in i.followup.sent[0].lower() and "above mine" in i.followup.sent[1]


async def test_timeout_checks_the_length_first():
    m, i, target = mod(), Interaction(), Member(5)
    await m.timeout(i, target, "29d", "chill")
    assert "28 days" in i.response.text and target.events == []
    await m.timeout(Interaction(), target, "1h", "chill")
    assert target.events[0][0] == "timeout" and m.logger.actions[-1].until == 1000.0 + 3600


async def test_every_third_warning_sends_them_to_the_corner():
    m = mod()
    for i in range(4):
        await m.warn(Interaction(), Member(5), f"rude {i}")
    assert m.corner.sent == [(5, "3 warnings. Last one: rude 2", None)]
    assert [a.count for a in m.logger.actions] == [1, 2, 3, 4]


async def test_purge_deletes_only_their_last_messages_and_keeps_the_delete_log_quiet():
    msgs = [Msg(i, 5 if i % 2 else 6) for i in range(10)]
    m = mod()
    await m.purge(Interaction(Channel(msgs)), Member(5), 3)
    assert m.logger.quieted == [1, 3, 5] and m.logger.actions[-1].count == 3


def test_commands():
    names = {c.name for c in mod_commands(mod())}
    assert names == {"kick", "ban", "timeout", "untimeout", "warn", "warnings", "purge"}
