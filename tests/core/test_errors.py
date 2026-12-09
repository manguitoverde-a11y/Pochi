import re
from pathlib import Path

from vid_down.core.errors import (NotFound, SessionExpired, SiteCoolingDown, ToolFailed, TooLarge,
                                  Unsupported, bug_message)
from vid_down.core.models import kind_for_path, new_job_id


def test_cooldown_message_minutes():
    e = SiteCoolingDown("instagram", until=1000 + 24 * 60 + 5, now=1000)
    assert e.user_message == "🤬 Insta's a huge baka! Wait ~25m."


def test_cooldown_message_hours():
    assert "~3h" in SiteCoolingDown("instagram", until=10_000 + 150 * 60, now=10_000).user_message


def test_tool_failed_hides_stderr():
    e = ToolFailed("yt-dlp", "Traceback ... secret")
    assert "Traceback" not in e.user_message and "Traceback" in e.log_detail


def test_session_expired_site_name():
    assert SessionExpired("x").user_message.startswith("😭 X broke")
    assert SessionExpired("instagram", first_detection=True).first_detection


def test_static_messages():
    assert Unsupported().user_message == "💢 B-Baka! I can't grab that one!"
    assert NotFound().user_message == "💨 That post is gone or hidden..."
    assert TooLarge(5).user_message == "📏 Senpai, too big! 50 MB max uwu"
    assert "20 MB" in TooLarge(5, limit_mb=20).user_message
    assert bug_message("ABC123") == "🚑 Send help, I died~ (job ABC123)"


def test_kind_for_path():
    assert kind_for_path(Path("a.MP4")) == "video"
    assert kind_for_path(Path("a.info.json")) is None
    assert kind_for_path(Path("x.gif")) == "animation"
    assert kind_for_path(Path("x.webp")) == "photo"
    assert kind_for_path(Path("x.mp4.part")) is None


def test_job_id_shape():
    assert re.fullmatch(r"[A-Z0-9]{6}", new_job_id())
