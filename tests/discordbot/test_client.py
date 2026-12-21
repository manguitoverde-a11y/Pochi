"""🎮 Discord glue: runs where discord.py is installed (on GitHub). Fake messages, no real Discord."""
import pytest

discord = pytest.importorskip("discord")

from pochi.discord.client import DiscordFront   # noqa: E402
from pochi.discord.token import DiscordToken    # noqa: E402

pytestmark = pytest.mark.anyio


class Watcher:
    def __init__(self, fixes):
        self.fixes_out, self.seen = fixes, []

    async def fixes(self, text):
        self.seen.append(text)
        return self.fixes_out


class Reply:
    id = 999


class Author:
    def __init__(self, bot=False):
        self.bot, self.id = bot, 7


class Channel:
    def __init__(self, sink):
        self.sink = sink

    async def send(self, text, **kw):
        self.sink.append((text, kw))
        return Reply()


class Message:
    def __init__(self, content, bot=False, guild=True):
        self.content, self.author, self.guild, self.id = content, Author(bot), object() if guild else None, 42
        self.replies, self.edits = [], []
        self.channel = Channel(self.replies)   # a plain message in the same channel, not a reply

    async def reply(self, text, **kw):
        raise AssertionError("Pochi posts a plain message, not a reply")

    async def edit(self, **kw):
        self.edits.append(kw)


async def notify(text):
    pass


def front(tmp_path, fixes):
    return DiscordFront(DiscordToken(tmp_path / "discord.json"), Watcher(fixes), notify)


async def test_a_fixable_link_gets_a_silent_reply_and_the_broken_preview_is_hidden(tmp_path):
    f = front(tmp_path, [("X", "https://fixupx.com/a/status/1")])
    m = Message("look https://x.com/a/status/1")
    await f.on_message(m)
    (text, kw), = m.replies
    assert text == "[X](https://fixupx.com/a/status/1) shared by <@7>"
    assert kw["allowed_mentions"].users is False   # shown, never pinged
    assert m.edits == [{"suppress": True}]
    assert f.replies.pop(42) == 999


@pytest.mark.parametrize("m", [Message("https://x.com/a/status/1", bot=True),
                               Message("https://x.com/a/status/1", guild=False), Message("no links")])
async def test_bots_dms_and_plain_messages_are_ignored(tmp_path, m):
    f = front(tmp_path, [("x", "https://fixupx.com/x")])
    await f.on_message(m)
    assert m.replies == [] and f.watcher.seen == []


async def test_nothing_fixable_means_silence(tmp_path):
    m = Message("https://example.com")
    await front(tmp_path, []).on_message(m)
    assert m.replies == [] and m.edits == []


def test_not_connected_without_a_token(tmp_path):
    f = front(tmp_path, [])
    assert not f.connected() and "not running" in f.status()


def test_discord_library_chatter_stays_out_of_the_console():
    """Voice warnings, 'logging in', 'session invalidated': Pochi's own lines say what matters."""
    import logging
    from pochi.discord.client import quiet_library
    quiet_library()
    assert logging.getLogger("discord.client").level >= logging.ERROR
    assert logging.getLogger("discord.gateway").level >= logging.WARNING
    assert discord.VoiceClient.warn_nacl is False


async def test_discord_reconnects_with_the_saved_token(tmp_path):
    f = front(tmp_path, [])
    f.store.save("saved-token")
    used = []

    async def connect(token):
        used.append(token)
    f.connect = connect
    assert await f.reconnect() is True and used == ["saved-token"]
    f.store.forget()
    assert await f.reconnect() is False
