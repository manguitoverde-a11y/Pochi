"""🛡️ Scam guard: catch fake Discord/Steam/Nitro links and copy-paste spam; never the real sites."""
import pytest

from pochi.discord.scam import SpamTracker, check

SCAMS = [
    "free nitro for everyone https://dlscord-gift.com/claim",
    "https://discord-nitro.gift/abc",
    "@everyone 3 months of nitro https://discrod.com/promo",
    "https://steamcommunlty.ru/tradeoffer/123",
    "steam gift 50$ https://steamcommunity-gift.com/x",
    "https://dіscord.com/airdrop",                     # a Cyrillic і
    "https://discordapp.gifts/nitro",
    "https://nitro-gift-free.xyz/",
    "free nitro here https://bit.ly/3abc",            # bait text + any link
]
FINE = [
    "https://discord.com/channels/1/2/3",
    "https://discord.gg/abcdef",
    "join https://discord.gift/realcode",             # Discord's real gift links
    "https://cdn.discordapp.com/attachments/1/2/a.png",
    "https://steamcommunity.com/id/someone",
    "https://store.steampowered.com/app/730",
    "https://discordpy.readthedocs.io/en/stable/",
    "https://top.gg/bot/123",
    "https://www.tiktok.com/@a/video/1",
    "i got nitro for my birthday lol",                # no link
    "https://steamdb.info/app/730/",
    "https://www.discogs.com/release/1",              # a music site, not a typo of discord
    "https://discord.me/coolserver",                  # well-known server lists
    "https://discords.com/servers/x",
    "https://discordbotlist.com/bots/x",
    "https://discordjs.guide/",
    "https://discordlookup.com/user/1",
]


@pytest.mark.parametrize("text", SCAMS)
def test_scams_are_caught(text):
    assert check(text) is not None


@pytest.mark.parametrize("text", FINE)
def test_real_sites_and_chat_are_fine(text):
    assert check(text) is None


def test_the_reason_names_the_site_safely():
    reason = check("https://dlscord-gift.com/claim")
    assert "dlscord-gift[.]com" in reason


def test_the_same_link_in_three_channels_within_a_minute_is_a_hacked_account():
    t = SpamTracker()
    text = "check this out https://example.com/x"
    assert t.add(5, 100, 1, text, when=0.0) == []
    assert t.add(5, 101, 2, text, when=10.0) == []
    hits = t.add(5, 102, 3, text, when=20.0)
    assert sorted(hits) == [(100, 1), (101, 2), (102, 3)]


def test_spread_out_or_different_messages_dont_count():
    t = SpamTracker()
    t.add(5, 100, 1, "https://a.example/x", when=0.0)
    t.add(5, 101, 2, "https://a.example/x", when=100.0)
    assert t.add(5, 102, 3, "https://a.example/x", when=200.0) == []
    assert t.add(6, 100, 4, "hello no link", when=0.0) == []


def test_recent_copies_of_a_message_are_found_for_deleting():
    t = SpamTracker()
    t.add(5, 100, 1, "free nitro https://x.example", when=0.0)
    t.add(5, 101, 2, "free nitro https://x.example", when=30.0)
    t.add(5, 101, 3, "something else", when=31.0)
    assert sorted(t.copies(5, "free nitro https://x.example", now=60.0)) == [(100, 1), (101, 2)]
