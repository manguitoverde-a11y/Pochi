"""🔴 Live alerts on a pretend server (runs where discord.py is installed)."""
import pytest

discord = pytest.importorskip("discord")

from pochi.discord.lives import LiveState, LiveStore       # noqa: E402
from pochi.discord.lives_glue import Lives, lives_commands  # noqa: E402
from pochi.engines.runner import RunResult                   # noqa: E402

pytestmark = pytest.mark.anyio


class Db:
    def __init__(self):
        self.kv = {}

    async def kv_get(self, k):
        return self.kv.get(k)

    async def kv_set(self, k, v):
        self.kv[k] = v


class Runner:
    def __init__(self):
        self.live, self.calls = False, []

    async def run(self, argv, *, timeout, stage, cwd=None, on_output=None):
        self.calls.append(argv)
        if self.live:
            return RunResult(0, '{"metadata": {"title": "hi"}, "streams": {"best": {}}}', "")
        return RunResult(1, '{"error": "No playable streams found"}', "")


class Channel:
    def __init__(self):
        self.sent = []

    async def send(self, text, **kw):
        self.sent.append((text, kw))


class Client:
    def __init__(self, ch):
        self.ch = ch

    def get_channel(self, cid):
        return self.ch if cid == 10 else None


async def test_an_alert_once_when_a_channel_goes_live():
    store, runner, ch = LiveStore(Db()), Runner(), Channel()
    await store.add(1, "https://kick.com/abc", channel_id=10, role_id=7)
    t = [0.0]
    lives = Lives(store, runner, state=LiveState(quiet_first=True), clock=lambda: t[0])
    lives.client = Client(ch)
    await lives.check_all()                 # offline at start
    runner.live, t[0] = True, 180.0
    await lives.check_all()
    t[0] = 360.0
    await lives.check_all()                 # still the same stream
    assert len(ch.sent) == 1
    text, kw = ch.sent[0]
    assert text.startswith("<@&7> 🔴 **abc** is live on Kick") and "hi" in text and kw["allowed_mentions"].roles
    assert runner.calls[0] == ["streamlink", "--json", "https://kick.com/abc"]


def test_commands():
    assert {c.name for c in lives_commands(Lives(LiveStore(Db()), Runner()))} == {"livealerts"}
