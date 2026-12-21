"""🔴 Live alerts: which channels, one alert per stream, and the alert line."""
import pytest

from pochi.discord.lives import LiveState, LiveStore, alert_text, channel_of, parse_check

pytestmark = pytest.mark.anyio


@pytest.mark.parametrize("text,expected", [
    ("https://www.twitch.tv/SomeOne", ("Twitch", "someone", "https://www.twitch.tv/someone")),
    ("twitch.tv/someone/videos", ("Twitch", "someone", "https://www.twitch.tv/someone")),
    ("https://kick.com/abc_1", ("Kick", "abc_1", "https://kick.com/abc_1")),
    ("https://www.tiktok.com/@woo.jung/live", ("TikTok", "woo.jung", "https://www.tiktok.com/@woo.jung/live")),
    ("tiktok.com/@woo", ("TikTok", "woo", "https://www.tiktok.com/@woo/live")),
])
def test_channel_links(text, expected):
    assert channel_of(text) == expected


@pytest.mark.parametrize("text", ["https://youtube.com/@x", "someone", "https://www.twitch.tv/directory",
                                  "https://www.tiktok.com/@x/video/1", "https://kick.com/"])
def test_not_a_channel(text):
    assert channel_of(text) is None


def test_reading_streamlinks_answer():
    assert parse_check('{"plugin": "twitch", "metadata": {"title": "chill stream"}, "streams": {"best": {}}}') == \
        (True, "chill stream")
    assert parse_check('{"error": "No playable streams found on this URL"}') == (False, None)
    assert parse_check("not json") == (False, None)


def test_one_alert_per_stream_and_short_drops_dont_count_as_new():
    s = LiveState(gap=600)
    url = "https://kick.com/abc"
    assert s.update(url, True, now=0) is True
    assert s.update(url, True, now=180) is False
    assert s.update(url, False, now=360) is False
    assert s.update(url, True, now=540) is False      # back within 10 minutes: same stream
    assert s.update(url, False, now=600) is False
    assert s.update(url, True, now=1500) is True      # 15 minutes later: a new stream


def test_the_first_check_after_starting_doesnt_alert_for_a_stream_already_going():
    s = LiveState(gap=600, quiet_first=True)
    assert s.update("https://kick.com/abc", True, now=0) is False
    assert s.update("https://kick.com/abc", True, now=180) is False


def test_alert_line():
    text = alert_text("Twitch", "someone", "https://www.twitch.tv/someone", "my *cool* stream", role_id=7)
    assert text.startswith("<@&7> 🔴 **someone** is live on Twitch")
    assert "my \\*cool\\* stream" in text and text.endswith("https://www.twitch.tv/someone")
    assert alert_text("Kick", "a", "https://kick.com/a", None, None).startswith("🔴 **a** is live on Kick")


class Db:
    def __init__(self):
        self.kv = {}

    async def kv_get(self, k):
        return self.kv.get(k)

    async def kv_set(self, k, v):
        self.kv[k] = v


async def test_subscriptions_per_server():
    st = LiveStore(Db())
    assert await st.add(1, "https://kick.com/a", channel_id=10, role_id=None) is True
    assert await st.add(1, "https://kick.com/a", channel_id=11, role_id=7) is True     # updated, not doubled
    await st.add(2, "https://kick.com/a", channel_id=20, role_id=None)
    assert [s["channel"] for s in await st.list(1)] == [11]
    assert sorted(await st.all_urls()) == ["https://kick.com/a"]
    assert [(g, s["channel"]) for g, s in await st.watchers("https://kick.com/a")] == [(1, 11), (2, 20)]
    assert await st.remove(1, "https://kick.com/a") is True and await st.list(1) == []
    assert await st.remove(1, "https://kick.com/a") is False
