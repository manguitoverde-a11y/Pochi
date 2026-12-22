import re
"""Every user-facing message comes from pochi/text/messages.py (the anime persona)."""
import pytest

from pochi.bot.parsing import media_target_error
from pochi.bot.status import queued_text, stage_text
from pochi.core.errors import (InvalidInput, NotFound, SessionExpired, SiteCoolingDown, TimedOut, ToolFailed,
                                  TooLarge, Unsupported, bug_message)
from pochi.processors.compress import plan_compress
from pochi.processors.trim import parse_trim
from pochi.text import messages as M


def test_queue_and_stages():
    assert queued_text(2, None) == "ur #2 in line bestie, don't go anywhere 🥺👉👈"
    assert queued_text(2, 170).startswith("#2 in line~ insta is napping") and re.search(r"\d\d:\d\d", queued_text(2, 170))
    assert M.queued_exact(1) == "#1 in line~ exact cuts take a sec, ur worth the effort ✂️"
    assert stage_text("downloading") in M.pool("DOWNLOADING")
    assert "making it extra pretty for u 🎀" in M.pool("PROCESSING") and stage_text("processing") in M.pool("PROCESSING")
    assert stage_text("compressing") in M.pool("COMPRESSING") and stage_text("sending") in M.pool("SENDING")


def test_errors():
    assert Unsupported().user_message == "i can't grab that kind of link 🫠 sowwy bestie"
    assert NotFound().user_message == "it's gone 😭 deleted or private"
    assert TimedOut("x", minutes=5).user_message == "5 mins for nothing 😭 i could've done my skincare, try again later"
    assert ToolFailed("t", "e").user_message == "that link fumbled me so bad 😭 try again?"
    assert TooLarge(1).user_message == "way too thicc for telegram 💀 max 50 MB"
    assert TooLarge(1, limit_mb=20).user_message == "way too thicc for telegram 💀 max 20 MB"
    assert M.PRIVATE_NETWORK == "no private network links, cutie 🥺"
    assert bug_message("ABC123") == "i tripped and fell 💫 (job ABC123)"


def test_site_names_and_waits_are_live():
    assert SiteCoolingDown("instagram", until=1000 + 24 * 60 + 5, now=1000).user_message == \
        "Insta needs a lil break rn 🥺 try again in ~25m"
    assert SiteCoolingDown("instagram", until=10_000 + 150 * 60, now=10_000).user_message == \
        "Insta needs a lil break rn 🥺 try again in ~3h"
    assert SessionExpired("instagram").user_message == "Insta broke 😭 i already told the boss"
    assert SessionExpired("x").user_message == "X broke 😭 i already told the boss"


def test_compression_refusals():
    with pytest.raises(TooLarge) as e:
        plan_compress(duration=3 * 3600, limit_bytes=50_000_000)
    assert e.value.user_message == "still too big even after squishing 😭 it's just too long"


@pytest.mark.parametrize("text,msg", [("abc", M.TRIM_USAGE), ("0:45-0:10", M.TRIM_ORDER)])
def test_trim_messages(text, msg):
    with pytest.raises(ValueError) as e:
        parse_trim(text)
    assert str(e.value) == msg


def test_other_messages_have_the_persona():
    assert media_target_error(False) == M.NO_VIDEO_TO_EDIT
    assert "pochi" in M.WELCOME and "/help" in M.WELCOME
    assert "besties" in M.PRIVATE_BOT and "sowwy" in M.PRIVATE_BOT
    assert InvalidInput(M.trim_past_end("0:05")).user_message == "the video is only 0:05 long, silly 💕"


def test_no_markdown_asterisks_in_plain_text_messages():
    from pochi.text import normal, pochi
    texts = [v for mod in (pochi, normal) for k, v in vars(mod).items() if k.isupper() and isinstance(v, str)]
    assert texts and not any("**" in t for t in texts)


def test_too_big_says_how_big_it_really_was():
    """A torrent listed as 1.7 GB can arrive at 2.1 GB: the person sees the real size next to the limit."""
    text = TooLarge(2_134_000_000, message="this one's over 2 GB").user_message
    assert text.startswith("this one's over 2 GB") and "2.13 GB" in text
    assert "312 MB" in TooLarge(312_400_000, limit_mb=50).user_message
    with M.speaking("normal"):
        assert "2.13 GB" in TooLarge(2_134_000_000, message="Too large.").user_message
    assert TooLarge(0).user_message == "way too thicc for telegram 💀 max 50 MB"   # size unknown: nothing added
