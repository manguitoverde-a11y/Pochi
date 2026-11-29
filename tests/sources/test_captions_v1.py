"""Captions match v1's labels and emojis exactly (with v2's safe escaping and 43-char fields)."""
from pathlib import Path

import pytest

from vid_down.engines.common import EngineOutput
from vid_down.sources.erome import Erome
from vid_down.sources.facebook import Facebook
from vid_down.sources.generic import Generic
from vid_down.sources.instagram import instagram_caption
from vid_down.sources.reddit import Reddit
from vid_down.sources.tiktok import TikTok
from vid_down.sources.twitch_clips import TwitchClips
from vid_down.sources.twitter import Twitter
from vid_down.sources.youtube import YouTube
from vid_down.sources.chan import chan_caption


def out(**info):
    return EngineOutput([Path("a.mp4")], [info])


@pytest.mark.parametrize("source,info,expected", [
    (YouTube(), dict(uploader="Chan", title="Hello"), "`🔴 YouTube @Chan\n✉: Hello`"),
    (TikTok(), dict(uploader="dancer", title="moves"), "`📲 TikTok @dancer\n✉: moves`"),
    (Facebook(), dict(uploader="Ana Lopez", description="our trip"), "`🟦 Facebook post by Ana Lopez\n✉: our trip`"),
    (Erome(), dict(user="someone", description="album"), "`💗 Erome @someone\n✉: album`"),
    (TwitchClips(), dict(uploader="streamer", title="clutch"), "`Twitch Clip by @streamer\n✉: clutch`"),
    (Generic(), dict(title="A title", description="A description"), "`❔ A title\n✉: A description`"),
    (Twitter(), dict(author={"name": "jack"}, content="just setting up"), "`✖ Post from @jack\n✉: just setting up`"),
])
def test_v1_captions(source, info, expected):
    assert source.caption(out(**info)) == expected


def test_reddit_uses_v1_two_spans():
    assert Reddit().caption(out(subreddit="WeirdThingsToLearn", title="The father saw")) == \
        "`🟧 Reddit | WeirdThingsToLearn`\n`✉ The father saw`"


def test_instagram_variants_like_v1():
    assert instagram_caption("cat.lover", "my cat", story=False) == "`📸 Instagram @cat.lover\n✉: my cat`"
    assert instagram_caption("cat.lover", None, story=False) == "`📸 Instagram @cat.lover`"
    assert instagram_caption(None, "my cat", story=False) == "`📸 Instagram\n✉: my cat`"
    assert instagram_caption(None, None, story=False) == "`📸 Instagram`"
    assert instagram_caption("cat.lover", "ignored", story=True) == "`📸 Instagram Story @cat.lover`"


def test_chan_like_v1_with_filename_and_board():
    assert chan_caption("1700000000000.webm", "wsg") == "`1700000000000.webm \n✉:From wsg`"
    assert chan_caption("a.webm", "wsg", "YLYL") == "`a.webm \n✉:From wsg - YLYL`"
    assert chan_caption("x" * 60 + ".webm", "gif").startswith("`" + "x" * 35 + " \n")


def test_long_text_still_cut_to_43_and_escaped():
    c = TikTok().caption(out(uploader="u`ser", title="t" * 200))
    title_line = c.split("\n")[1]
    assert title_line == "✉: " + "t" * 40 + "...`" and "u\\`ser" in c
