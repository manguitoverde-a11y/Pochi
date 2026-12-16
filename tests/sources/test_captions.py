"""Captions: line 1 = who (emoji + bold name • @handle/badge), line 2 = the post's text in italics.
Telegram HTML, every field escaped and cut short, never a dangling bullet or an empty tag."""
from pathlib import Path

import pytest

from pochi.engines.common import EngineOutput
from pochi.sources.chan import chan_caption
from pochi.sources.erome import Erome
from pochi.sources.facebook import Facebook
from pochi.sources.generic import Generic
from pochi.sources.instagram import instagram_caption
from pochi.sources.reddit import Reddit
from pochi.sources.tiktok import TikTok
from pochi.sources.twitch_clips import TwitchClips
from pochi.sources.twitter import Twitter
from pochi.sources.youtube import YouTube
from pochi.text import captions as C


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
    from pochi.text.captions import plain
    assert plain("🔴 <b>A &amp; B</b>\n<i>x &lt;3</i>") == "🔴 A & B\nx <3"


def test_twitch_vod_links_get_the_badge():
    assert Generic().caption_for(out(uploader="somebody", title="speedrun"), "https://www.twitch.tv/videos/123") == \
        "🟪 <b>somebody</b> • <code>VOD</code>\n<i>speedrun</i>"


# --- one short line under the header -------------------------------------------------------------------

def test_the_caption_line_is_one_short_line_without_hashtags():
    c = C.caption("instagram", handle="someone", text="wish them the best 😭🙏 #h3h3 #ethanklein #comedy")
    assert c.split("\n")[1] == "<i>wish them the best 😭🙏</i>"


def test_long_text_is_cut_at_a_word():
    line = C.line("Getting cracked by this DEMON GIRL teaches us a lesson")
    assert len(line) <= C.LINE_MAX == 30
    assert line == "Getting cracked by this DEMON…"


def test_only_hashtags_means_no_second_line():
    assert C.caption("tiktok", handle="someone", text="#fyp #viral #foryou") == "🎵 <b>@someone</b>"


def test_one_long_word_is_still_cut():
    assert C.line("a" * 80) == "a" * 29 + "…"


def test_every_hashtag_goes_even_mid_sentence():
    assert C.line("so #blessed with this view") == "so with this view"
    assert C.line("#throwback to summer #2019 #fun") == "to summer"
    assert C.line("#fyp") == ""
