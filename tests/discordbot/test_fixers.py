"""🎮 Discord: which links get a fixed preview, and with which fixer sites."""
import pytest

from pochi.discord.fixers import candidates, find_links, label, needs_opening, site_of


def test_finds_links_but_not_hidden_ones():
    text = ("look https://x.com/a/status/1 and <https://x.com/b/status/2> and ||https://x.com/c/status/3|| "
            "again https://x.com/a/status/1")
    assert find_links(text) == ["https://x.com/a/status/1"]


def test_at_most_five_links():
    text = " ".join(f"https://x.com/u/status/{i}" for i in range(8))
    assert len(find_links(text)) == 5


def test_trailing_punctuation_is_not_part_of_the_link():
    assert find_links("wow (https://x.com/a/status/1).") == ["https://x.com/a/status/1"]


@pytest.mark.parametrize("url,first", [
    ("https://x.com/a/status/1?s=20", "https://fixupx.com/a/status/1"),
    ("https://twitter.com/a/status/1", "https://fixupx.com/a/status/1"),
    ("https://mobile.twitter.com/a/status/1", "https://fixupx.com/a/status/1"),
    ("https://www.tiktok.com/@a/video/123?is_from_webapp=1", "https://tnktok.com/@a/video/123"),
    ("https://www.instagram.com/reel/ABC/?igsh=xyz", "https://kkinstagram.com/reel/ABC/"),
    ("https://old.reddit.com/r/a/comments/b/c/", "https://rxddit.com/r/a/comments/b/c/"),
    ("https://bsky.app/profile/a/post/b", "https://fxbsky.app/profile/a/post/b"),
    ("https://www.threads.net/@a/post/B", "https://fixthreads.net/@a/post/B"),
    ("https://clips.twitch.tv/Abc", "https://clips.fxtwitch.tv/Abc"),
    ("https://www.pixiv.net/en/artworks/1", "https://phixiv.net/en/artworks/1"),
    ("https://www.facebook.com/reel/123/?mibextid=x", "https://facebookez.com/reel/123/"),
    ("https://m.facebook.com/somepage/videos/456/", "https://facebookez.com/somepage/videos/456/"),
    ("https://www.facebook.com/watch/?v=789&ref=x", "https://facebookez.com/watch/?v=789"),
])
def test_first_fixer_for_each_site(url, first):
    assert candidates(url)[0] == first


def test_every_site_has_a_backup_where_one_exists():
    assert candidates("https://x.com/a/status/1")[1:] == ["https://fxtwitter.com/a/status/1",
                                                         "https://vxtwitter.com/a/status/1"]


@pytest.mark.parametrize("url", ["https://www.youtube.com/watch?v=x", "https://example.com/v.mp4",
                                 "https://x.com/home", "https://www.instagram.com/someone/"])
def test_sites_that_preview_fine_or_pages_without_a_post_are_left_alone(url):
    assert candidates(url) == []


def test_site_names_for_the_logs():
    assert site_of("https://vm.tiktok.com/ZM1/") == "TikTok" and site_of("https://x.com/a/status/1") == "X"
    assert site_of("https://example.com/") is None


def test_short_links_are_opened_first():
    assert needs_opening("https://fb.watch/abc/") and needs_opening("https://www.facebook.com/share/r/XyZ/")
    assert needs_opening("https://vm.tiktok.com/ZM1/") and needs_opening("https://www.reddit.com/r/a/s/Xy")
    assert not needs_opening("https://www.tiktok.com/@a/video/1")


def test_label_is_the_original_link_without_the_noise():
    assert label("https://www.x.com/a/status/1?s=20") == "x.com/a/status/1"
    assert len(label("https://x.com/" + "a" * 200)) <= 80
