import re

from vid_down.text.captions import INSTAGRAM, YOUTUBE, build_caption, clip
from vid_down.text.urls import extract_urls


def test_trailing_punctuation_and_dupes():
    t = "look (https://youtu.be/abc). and https://youtu.be/abc, also https://x.com/a/status/1>"
    assert extract_urls(t) == ["https://youtu.be/abc", "https://x.com/a/status/1"]


def test_balanced_paren_kept():
    assert extract_urls("https://en.wikipedia.org/wiki/A_(b)") == ["https://en.wikipedia.org/wiki/A_(b)"]


def test_entity_urls_included():
    assert extract_urls("click", ["https://youtu.be/z"]) == ["https://youtu.be/z"]


def test_bare_domain_ignored():
    assert extract_urls("youtube.com/watch?v=1") == []


def test_caption_hostile_text():
    c = build_caption(YOUTUBE, "a`b\\c", "x_*[]()~>#+-=|{}.!" + "y" * 5000)
    assert c.startswith("`") and c.endswith("`") and len(c) <= 1024
    inner = c[1:-1]
    assert "\\`" in inner and "\\\\" in inner
    assert not re.search(r"(?<!\\)`", inner)


def test_caption_no_title_one_line():
    c = build_caption(INSTAGRAM, "@user")
    assert "\n" not in c and "@user" in c


def test_clip():
    assert clip(None) == "" and clip("a\n\n b") == "a b" and clip("x" * 50) == "x" * 40 + "..."
