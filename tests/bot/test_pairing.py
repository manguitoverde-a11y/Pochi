"""/trim, /convert and /audio find their video even when it arrives as a separate message:
forwarding a video with the command as the comment (Telegram sends the text first), or sending the
video first and typing the command after it."""
import asyncio

import pytest

from vid_down.bot.pairing import COMMAND_WAIT_S, VIDEO_WINDOW_S, Pairer


class Clock:
    now = 100.0

    def __call__(self):
        return self.now


@pytest.mark.anyio
async def test_forwarded_video_picks_up_the_command_sent_just_before_it():
    p = Pairer(Clock())
    pending = p.offer_command(5, "trim", "0:10-0:45")
    waiting = asyncio.create_task(p.wait(pending, timeout=1))
    await asyncio.sleep(0)
    claimed = p.claim_command(5)                     # the forwarded video arrives
    assert (claimed.cmd, claimed.args) == ("trim", "0:10-0:45")
    assert await waiting is True                     # the command handler stays quiet: the video took it
    assert p.claim_command(5) is None                # used once


@pytest.mark.anyio
async def test_a_command_with_no_video_coming_gives_up_quickly():
    p = Pairer(Clock())
    pending = p.offer_command(5, "trim", "0:10-0:45")
    assert await p.wait(pending, timeout=0.01) is False   # → show "reply to a video…"
    assert p.claim_command(5) is None                     # a later video doesn't get trimmed by surprise
    assert COMMAND_WAIT_S <= 5


def test_a_video_sent_first_is_used_by_the_next_command():
    clock = Clock()
    p = Pairer(clock)
    p.offer_video(5, "FILE1", 3_000_000, 42)
    clock.now += VIDEO_WINDOW_S - 1
    assert p.claim_video(5) == ("FILE1", 3_000_000, 42)
    assert p.claim_video(5) is None                  # used once


def test_old_videos_and_other_chats_are_ignored():
    clock = Clock()
    p = Pairer(clock)
    p.offer_video(5, "FILE1", 1, 42)
    assert p.claim_video(6) is None                  # someone else's chat
    clock.now += VIDEO_WINDOW_S + 1
    assert p.claim_video(5) is None                  # too long ago


def test_the_newest_video_wins():
    p = Pairer(Clock())
    p.offer_video(5, "OLD", 1, 1)
    p.offer_video(5, "NEW", 2, 2)
    assert p.claim_video(5) == ("NEW", 2, 2)
