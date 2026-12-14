"""🚀 Big files: Pochi's own Telegram server lets her send up to 1.5 GB.
Short videos are still squeezed to 40 MB (WhatsApp-friendly); long or huge ones go as they are."""
import pytest

from vid_down.config import Settings, big_settings
from vid_down.engines.ytdlp import fit_selector
from vid_down.processors.telegram_ready import size_plan

MB = 1_000_000


def normal():
    return Settings(bot_token="1:x", admin_id=1)


def big():
    return big_settings(normal())


def test_big_mode_raises_the_limits_but_keeps_the_squeeze_size():
    s = big()
    assert s.big_files and s.max_upload_bytes == 1500 * MB and s.max_download_bytes == 1500 * MB
    assert s.max_fetch_bytes > s.max_upload_bytes
    assert s.squeeze_to_bytes == 50 * MB          # compressing still aims for ~40 MB
    assert normal().max_upload_bytes == 50 * MB and not normal().big_files


@pytest.mark.parametrize("size, secs, plan", [
    (30 * MB, 60, "send"),            # already small
    (120 * MB, 200, "squeeze"),       # ≤150 MB and ≤5 min: worth squeezing to 40 MB
    (149 * MB, 300, "squeeze"),
    (140 * MB, 20 * 60, "send"),      # too long to look good at 40 MB: send as is
    (151 * MB, 60, "send"),           # over 150 MB: send as is
    (900 * MB, 3600, "send"),
    (1600 * MB, 600, "too_big"),      # over the 1.5 GB cap
    (120 * MB, None, "squeeze"),      # unknown length: try
])
def test_big_mode_size_rules(size, secs, plan):
    assert size_plan(big(), size, secs) == plan


def test_normal_mode_squeezes_everything_over_50_mb():
    assert size_plan(normal(), 40 * MB, 60) == "send"
    assert size_plan(normal(), 900 * MB, 3600) == "squeeze"


def test_format_choice_prefers_small_then_the_cap():
    sel = fit_selector(50 * MB, cap_bytes=1500 * MB)
    parts = sel.split("/")
    assert "42500000" in parts[0]            # 1st choice: fits 50 MB
    assert any("1275000000" in p for p in parts[2:])   # then: fits 1.5 GB
    assert parts[-1] == "b"                  # then: anything
    assert fit_selector(50 * MB) == fit_selector(50 * MB, cap_bytes=50 * MB)   # normal mode unchanged


def test_whatsapp_popup_fits_telegram_alerts():
    from vid_down.text import messages as M
    for persona in M.ORDER:
        with M.speaking(persona):
            assert len(M.WHATSAPP_INFO) <= 200, persona
            assert "Document" in M.WHATSAPP_INFO


def test_big_uploads_get_more_time():
    from vid_down.delivery.telegram import send_timeout
    s = normal()
    assert send_timeout(s, 40 * MB) == s.timeout_send_s          # small: the usual 10 minutes
    assert send_timeout(s, 1500 * MB) >= 1500 * MB / 150_000     # 1.5 GB even on a slow upload (~1.2 Mbps)
