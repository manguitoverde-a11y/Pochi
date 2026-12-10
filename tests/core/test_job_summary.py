import pytest

from vid_down.core.errors import (InvalidInput, NotFound, SessionExpired, SiteCoolingDown, TelegramRefused, TimedOut,
                                  ToolFailed, TooLarge, Unsupported)
from vid_down.core.summary import describe_failure


@pytest.mark.parametrize("err,text", [
    (Unsupported(), "link or site not supported"),
    (NotFound(), "post deleted, private or region-locked"),
    (TimedOut("download"), "took too long (download)"),
    (ToolFailed("yt-dlp", "ERROR: boom"), "yt-dlp failed: ERROR: boom"),
    (TooLarge(5), "file too big"),
    (SiteCoolingDown("instagram", 100, 0), "Instagram is cooling down"),
    (SessionExpired("x"), "X session expired (send new cookies with /cookies)"),
    (InvalidInput("bad"), "bad input from the user"),
    (TelegramRefused("Bad Request: X"), "Telegram refused the file: Bad Request: X"),
])
def test_describe_failure(err, text):
    assert describe_failure(err) == text
