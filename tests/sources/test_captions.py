"""Captions: line 1 = who (emoji + bold name • @handle/badge), line 2 = the post's text in italics.
Telegram HTML, every field escaped and cut short, never a dangling bullet or an empty tag."""
from pathlib import Path

import pytest

from vid_down.engines.common import EngineOutput
from vid_down.sources.chan import chan_caption
from vid_down.sources.erome import Erome
from vid_down.sources.facebook import Facebook
from vid_down.sources.generic import Generic
from vid_down.sources.instagram import instagram_caption
from vid_down.sources.reddit import Reddit
from vid_down.sources.tiktok import TikTok
from vid_down.sources.twitch_clips import TwitchClips
from vid_down.sources.twitter import Twitter
from vid_down.sources.youtube import YouTube
from vid_down.text import captions as C


def out(**info):
    return EngineOutput([Path("a.mp4")], [info])


@pytest.mark.parametrize("source,info,expected", [
    (YouTube(), dict(uploader="Chan", title="Hello"), "🔴 <b>Chan</b>\n<i>Hello</i>"),
    (TikTok(), dict(uploader="dancer", title="moves"), "🎵 <b>@dancer</b>\n<i>moves</i>"),
    (Facebook(), dict(uploader="Ana Lopez", description="our trip"), "🟦 <b>Ana Lopez</b>\n<i>our trip</i>"),
    (Erome(), dict(user="someone", description="album"), "💗 <b>Erome</b> • <code>@someone</code>\n<i>album</i>"),
    (TwitchClips(), dict(uploader="streamer", title="clutch"), "🟪 <b>streamer</b>\n<i>clutch</i>"),
    (Twitter(), dict(author={"name": "jack"}, content="just setting up"),
     "✖ <b>Post</b> • <code>@jack</code>\n<i>just setting up</i>"),
])
def test_each_platform(source, info, expected):
    assert source.caption(out(**info)) == expected


def test_missing_names_fall_back_to_the_platform():
    assert YouTube().caption(out(title="Hello")) == "🔴 <b>YouTube</b>\n<i>Hello</i>"
    assert TikTok().caption(out()) == "🎵 <b>TikTok</b>"
    assert Twitter().caption(out(content="hi")) == "✖ <b>X</b>\n<i>hi</i>"


def test_reddit():
    assert Reddit().caption_for(out(subreddit="WeirdThingsToLearn", title="The father saw"),
                                "https://reddit.com/r/WeirdThingsToLearn/comments/x/y") == \
        "🟧 <b>r/WeirdThingsToLearn</b>\n<i>The father saw</i>"


def test_instagram_posts_and_stories():
    assert instagram_caption("cat.lover", "my cat", story=False) == \
        "📸 <b>Post</b> • <code>@cat.lover</code>\n<i>my cat</i>"
    assert instagram_caption("cat.lover", None, story=False) == "📸 <b>Post</b> • <code>@cat.lover</code>"
    assert instagram_caption(None, "my cat", story=False) == "📸 <b>Instagram</b>\n<i>my cat</i>"
    assert instagram_caption("cat.lover", "ignored", story=True) == "📸 <b>Story</b> • <code>@cat.lover</code>"


def test_4chan_shows_board_and_thread():
    assert chan_caption("1700000000000.webm", "wsg", "comfy train rides") == "🍀 <b>/wsg/</b>\n<i>comfy train rides</i>"
    assert chan_caption("a.webm", "wsg") == "🍀 <b>/wsg/</b>"
    assert chan_caption("a.webm", None) == "🍀 <b>4chan</b>"


@pytest.mark.parametrize("url,info,expected", [
    ("https://vimeo.com/1", dict(uploader="Studio", title="Short film"), "🟦 <b>Studio</b>\n<i>Short film</i>"),
    ("https://bsky.app/profile/a/post/1", dict(uploader="ana.bsky.social", title="hi"),
     "🦋 <b>Post</b> • <code>@ana.bsky.social</code>\n<i>hi</i>"),
    ("https://www.pinterest.com/pin/1", dict(uploader="cr", title="Beach"), "📌 <b>Pin</b> • <code>@cr</code>\n<i>Beach</i>"),
    ("https://kick.com/video/1", dict(uploader="streamerx", title="gg"), "🟩 <b>streamerx</b>\n<i>gg</i>"),
    ("https://example.org/v/1", dict(title="A title", description="x"), "🛸 <code>example.org</code>\n<i>A title</i>"),
])
def test_other_sites_by_domain(url, info, expected):
    assert Generic().caption_for(out(**info), url) == expected


def test_twitch_vod_badge_and_live_badge():
    assert C.caption("twitch", name="somebody", badge="VOD", text="speedrun") == \
        "🟪 <b>somebody</b> • <code>VOD</code>\n<i>speedrun</i>"
    assert C.caption("twitch", name="somebody", badge="LIVE") == "🟪 <b>somebody</b> • <code>LIVE</code>"


def test_custom_labels_from_the_boss():
    C.set_custom_label("example.tv", "🎬", "ExampleTV")
    try:
        assert Generic().caption_for(out(uploader="chan1", title="ep 1"), "https://www.example.tv/w/1") == \
            "🎬 <b>chan1</b>\n<i>ep 1</i>"
        assert Generic().caption_for(out(title="ep 1"), "https://example.tv/w/1") == "🎬 <b>ExampleTV</b>\n<i>ep 1</i>"
    finally:
        C.set_custom_label("example.tv", None, None)


def test_escaped_and_cut_short_and_no_empty_pieces():
    c = TikTok().caption(out(uploader="a<b>&c", title="<script>" + "t" * 200))
    first, second = c.split("\n")
    assert first == "🎵 <b>@a&lt;b&gt;&amp;c</b>"
    assert second.startswith("<i>&lt;script&gt;") and second.endswith("…</i>")
    assert len(C.clip("t" * 200)) == C.TEXT_MAX
    assert C.caption("youtube", name="  ", text="   ") == "🔴 <b>YouTube</b>"
    assert "None" not in C.caption("x", name=None, handle=None, text=None)


def test_plain_text_fallback_strips_the_html():
    from vid_down.text.captions import plain
    assert plain("🔴 <b>A &amp; B</b>\n<i>x &lt;3</i>") == "🔴 A & B\nx <3"


def test_twitch_vod_links_get_the_badge():
    assert Generic().caption_for(out(uploader="somebody", title="speedrun"), "https://www.twitch.tv/videos/123") == \
        "🟪 <b>somebody</b> • <code>VOD</code>\n<i>speedrun</i>"
