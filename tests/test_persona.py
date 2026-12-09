"""Every user-facing message comes from vid_down/text/messages.py (the anime persona)."""
import pytest

from vid_down.bot.parsing import media_target_error
from vid_down.bot.status import queued_text, stage_text
from vid_down.bot.users import WELCOME
from vid_down.core.errors import (InvalidInput, NotFound, SessionExpired, SiteCoolingDown, TimedOut, ToolFailed,
                                  TooLarge, Unsupported, bug_message)
from vid_down.core.netguard import LOCAL_MESSAGE
from vid_down.processors.compress import plan_compress
from vid_down.processors.trim import parse_trim
from vid_down.text import messages as M


def test_queue_and_stages():
    assert queued_text(2, None) == "💤 You're #2 in line, Senpai~"
    assert queued_text(2, 170) == "💤 #2 · Insta in ~3m, okay?"
    assert M.queued_exact(1) == "✂️ #1 · Say bye to your balls! (exact cut, it's slow~)"
    assert stage_text("downloading") == "⬇️ Downloading it now~ desu!"
    assert stage_text("processing") == "✨ Working my magic nya~!"
    assert stage_text("compressing") == "📦 Squishing under 50 MB... be patient, Senpai~"
    assert stage_text("sending") == "💞 Sending it over~"


def test_errors():
    assert Unsupported().user_message == "💢 B-Baka! I can't grab that one!"
    assert NotFound().user_message == "💨 That post is gone or hidden..."
    assert TimedOut("x").user_message == "🩻 Took too long, sumimasen Senpai~"
    assert ToolFailed("t", "e").user_message == "🙅‍♀️ uwu Couldn't grab it. Try again."
    assert TooLarge(1).user_message == "📏 Senpai, too big! 50 MB max uwu"
    assert TooLarge(1, limit_mb=20).user_message == "📏 Senpai, too big! 20 MB max uwu"
    assert LOCAL_MESSAGE == "⚠️ H-Hey! No private networks! u//u"
    assert bug_message("ABC123") == "🚑 Send help, I died~ (job ABC123)"


def test_site_names_and_waits_are_live():
    assert SiteCoolingDown("instagram", until=1000 + 24 * 60 + 5, now=1000).user_message == \
        "🤬 Insta's a huge baka! Wait ~25m."
    assert SiteCoolingDown("instagram", until=10_000 + 150 * 60, now=10_000).user_message == \
        "🤬 Insta's a huge baka! Wait ~3h."
    assert SessionExpired("instagram").user_message == "😭 Insta broke! I told Onii-chan."
    assert SessionExpired("x").user_message == "😭 X broke! I told Onii-chan."


def test_compression_refusals():
    with pytest.raises(TooLarge) as e:
        plan_compress(duration=3 * 3600, limit_bytes=50_000_000)
    assert e.value.user_message == "🥵 Still huge after sitting on it!"


@pytest.mark.parametrize("text,msg", [("abc", M.TRIM_USAGE), ("0:45-0:10", M.TRIM_ORDER)])
def test_trim_messages(text, msg):
    with pytest.raises(ValueError) as e:
        parse_trim(text)
    assert str(e.value) == msg


def test_other_messages_have_the_persona():
    assert media_target_error(False) == M.NO_VIDEO_TO_EDIT
    assert WELCOME == M.WELCOME and "Kyaa" in WELCOME and "/help" in WELCOME
    assert "private bot" in M.PRIVATE_BOT and "Gomen" in M.PRIVATE_BOT
    assert InvalidInput(M.trim_past_end("0:05")).user_message == "⏱️ The video is only 0:05 long, baka~"


def test_no_markdown_asterisks_in_plain_text_messages():
    texts = [v for k, v in vars(M).items() if k.isupper() and isinstance(v, str)]
    assert texts and not any("**" in t for t in texts)
