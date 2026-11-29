import pytest

from vid_down.config import ConfigError, load_settings, read_env_file

BASE = {"BOT_TOKEN": "123:abc",
        "VID_DOWN_ADMIN_ID": "10", "VID_DOWN_ALLOWED_USER_IDS": "11, 12",
        "VID_DOWN_IG_USER_AGENT": "UA/1"}


def test_load_settings_minimal():
    s = load_settings(BASE)
    assert s.allowed_user_ids == frozenset({10, 11, 12})
    assert s.ig_daily_budget == 40 and s.timeout_job_s == 1800
    assert s.ig_cookies.name == "instagram.cookies.txt"
    assert s.x_cookies.name == "x.cookies.txt"
    assert s.max_upload_bytes == 50_000_000      # stay under Telegram's 50 MB even if it counts decimal MB
    assert s.max_download_bytes == 20_000_000
    assert s.max_fetch_bytes == 1024 * 1024 * 1024
    assert not hasattr(s, "api_hash") and not hasattr(s, "api_base_url")


def test_override_numbers():
    s = load_settings({**BASE, "VID_DOWN_IG_DAILY_BUDGET": "5", "VID_DOWN_CACHE_ENABLED": "false"})
    assert s.ig_daily_budget == 5 and s.cache_enabled is False


def test_load_settings_reports_all_missing():
    with pytest.raises(ConfigError) as e:
        load_settings({})
    assert "BOT_TOKEN" in str(e.value) and "VID_DOWN_ADMIN_ID" in str(e.value)
    assert "API_HASH" not in str(e.value)


def test_read_env_file(tmp_path):
    p = tmp_path / "x.env"
    p.write_text("# comment\n\nA=1\nB=\"two words\"\n")
    assert read_env_file(p) == {"A": "1", "B": "two words"}
