import re
"""Every user-facing message comes from vid_down/text/messages.py (the anime persona)."""
import pytest

from vid_down.bot.parsing import media_target_error
from vid_down.bot.status import queued_text, stage_text
from vid_down.core.errors import (InvalidInput, NotFound, SessionExpired, SiteCoolingDown, TimedOut, ToolFailed,
                                  TooLarge, Unsupported, bug_message)
from vid_down.processors.compress import plan_compress
from vid_down.processors.trim import parse_trim
from vid_down.text import messages as M


def test_queue_and_stages():
    assert queued_text(2, None) == "ur #2 in line, wait for pochi ok? 🥺"
    assert queued_text(2, 170).startswith("#2 in line~ insta needs a break") and re.search(r"\d\d:\d\d", queued_text(2, 170))
    assert M.queued_exact(1) == "#1 in line~ exact cuts take a bit, worth it ✂️"
    assert stage_text("downloading") in M.pool("DOWNLOADING")
    assert "making it all pretty for u nya~ 🎀" in M.pool("PROCESSING") and stage_text("processing") in M.pool("PROCESSING")
    assert stage_text("compressing") in M.pool("COMPRESSING") and stage_text("sending") in M.pool("SENDING")


def test_errors():
    assert Unsupported().user_message == "hmm i can't grab that kind of link… sowwy uwu"
    assert NotFound().user_message == "it's gone… deleted or private, sowwy (╥﹏╥)"
    assert TimedOut("x", minutes=5).user_message == "5 mins for nothing?! i could've done my skincare, retry later 💅"
    assert ToolFailed("t", "e").user_message == "i twied my best but it bwoke 💔 try again?"
    assert TooLarge(1).user_message == "way too thicc for telegram, max 50 MB 😳"
    assert TooLarge(1, limit_mb=20).user_message == "way too thicc for telegram, max 20 MB 😳"
    assert M.PRIVATE_NETWORK == "h-hey! no private network links!! (￣^￣)"
    assert bug_message("ABC123") == "uwaa pochi tripped and fell 💫 (job ABC123)"


def test_site_names_and_waits_are_live():
    assert SiteCoolingDown("instagram", until=1000 + 24 * 60 + 5, now=1000).user_message == \
        "Insta is being mean rn 😤 try again in ~25m"
    assert SiteCoolingDown("instagram", until=10_000 + 150 * 60, now=10_000).user_message == \
        "Insta is being mean rn 😤 try again in ~3h"
    assert SessionExpired("instagram").user_message == "Insta bwoke… i told the boss 🥺"
    assert SessionExpired("x").user_message == "X bwoke… i told the boss 🥺"


def test_compression_refusals():
    with pytest.raises(TooLarge) as e:
        plan_compress(duration=3 * 3600, limit_bytes=50_000_000)
    assert e.value.user_message == "still too big even after squishing… it's just too long 😭"


@pytest.mark.parametrize("text,msg", [("abc", M.TRIM_USAGE), ("0:45-0:10", M.TRIM_ORDER)])
def test_trim_messages(text, msg):
    with pytest.raises(ValueError) as e:
        parse_trim(text)
    assert str(e.value) == msg


def test_other_messages_have_the_persona():
    assert media_target_error(False) == M.NO_VIDEO_TO_EDIT
    assert "kyaa" in M.WELCOME and "/help" in M.WELCOME
    assert "besties" in M.PRIVATE_BOT and "sowwy" in M.PRIVATE_BOT
    assert InvalidInput(M.trim_past_end("0:05")).user_message == "the video is only 0:05 long, baka~"


def test_no_markdown_asterisks_in_plain_text_messages():
    from vid_down.text import normal, pochi
    texts = [v for mod in (pochi, normal) for k, v in vars(mod).items() if k.isupper() and isinstance(v, str)]
    assert texts and not any("**" in t for t in texts)
