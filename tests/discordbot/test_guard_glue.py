"""🛡️ Scam guard and the edit/delete log with pretend messages (runs where discord.py is installed)."""
import pytest

discord = pytest.importorskip("discord")

from pochi.discord.corner import COMPROMISED          # noqa: E402
from pochi.discord.guard_glue import Guard, exempt    # noqa: E402
from pochi.discord.scam import SpamTracker            # noqa: E402

pytestmark = pytest.mark.anyio


class Perms:
    def __init__(self, admin=False, mod=False):
        self.administrator, self.manage_messages, self.moderate_members = admin, mod, mod


class Author:
    def __init__(self, aid=5, bot=False, admin=False, mod=False):
        self.id, self.bot, self.guild_permissions = aid, bot, Perms(admin, mod)


class Partial:
    def __init__(self, channel, mid):
        self.channel, self.mid = channel, mid

    async def delete(self):
        self.channel.deleted.append(self.mid)


class Channel:
    def __init__(self, cid):
        self.id, self.deleted = cid, []

    def get_partial_message(self, mid):
        return Partial(self, mid)


class Guild:
    def __init__(self):
        self.chans = {c: Channel(c) for c in (100, 101, 102)}

    def get_channel(self, cid):
        return self.chans.get(cid)


class Message:
    def __init__(self, guild, channel, mid, text, author=None):
        self.guild, self.channel, self.id, self.content = guild, guild.get_channel(channel), mid, text
        self.author = author or Author()
        self.attachments, self.jump_url = [], "https://discord.com/channels/1/2/3"


class Logger:
    def __init__(self):
        self.private_lines, self._quiet = [], set()

    def quiet(self, ids):
        self._quiet |= set(ids)

    def is_quiet(self, mid):
        return mid in self._quiet

    async def private(self, guild, text):
        self.private_lines.append(text)


class Corner:
    def __init__(self):
        self.put_calls = []

    async def put(self, guild, member, reason, mod_id, note=None):
        self.put_calls.append((member.id, mod_id, note))
        return None, None, None


def guard():
    return Guard(Logger(), Corner(), SpamTracker())


async def test_a_scam_link_is_deleted_and_the_account_goes_to_the_corner():
    g, gd = Guild(), guard()
    handled = await gd.on_message(Message(g, 100, 1, "free nitro https://dlscord-gift.com/x"))
    assert handled and g.chans[100].deleted == [1]
    assert gd.corner.put_calls == [(5, None, COMPROMISED)]
    assert "dlscord-gift[.]com" in gd.logger.private_lines[-1]


async def test_copy_paste_spam_in_three_channels_deletes_all_three():
    g, gd = Guild(), guard()
    text = "look https://unknown.example/x"
    assert not await gd.on_message(Message(g, 100, 1, text))
    assert not await gd.on_message(Message(g, 101, 2, text))
    assert await gd.on_message(Message(g, 102, 3, text))
    assert [g.chans[c].deleted for c in (100, 101, 102)] == [[1], [2], [3]]


@pytest.mark.parametrize("author", [Author(admin=True), Author(mod=True), Author(bot=True)])
async def test_admins_mods_and_bots_are_never_touched(author):
    g, gd = Guild(), guard()
    assert not await gd.on_message(Message(g, 100, 1, "https://dlscord-gift.com/x", author)) and exempt(author)


async def test_normal_messages_pass():
    g, gd = Guild(), guard()
    assert not await gd.on_message(Message(g, 100, 1, "https://www.tiktok.com/@a/video/1"))


async def test_deleted_and_edited_messages_go_to_the_private_log_but_not_pochis_own():
    g, gd = Guild(), guard()
    await gd.on_delete(Message(g, 100, 7, "i said something"))
    assert "i said something" in gd.logger.private_lines[-1] and "<@5>" in gd.logger.private_lines[-1]
    gd.logger.quiet([8])
    await gd.on_delete(Message(g, 100, 8, "scam"))
    assert len(gd.logger.private_lines) == 1
    await gd.on_edit(Message(g, 100, 9, "before"), Message(g, 100, 9, "after"))
    assert "before" in gd.logger.private_lines[-1] and "after" in gd.logger.private_lines[-1]
