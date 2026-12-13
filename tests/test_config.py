import pytest

from vid_down.config import ConfigError, load_settings, read_env_file

BASE = {"BOT_TOKEN": "123:abc",
        "VID_DOWN_ADMIN_ID": "10", "VID_DOWN_ALLOWED_USER_IDS": "11, 12",
        "VID_DOWN_IG_USER_AGENT": "UA/1"}


def test_load_settings_minimal():
    s = load_settings(BASE)
    assert s.allowed_user_ids == frozenset({10, 11, 12})
    assert s.ig_daily_budget == 40 and s.timeout_job_s == 300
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


def test_time_limits_are_managed_by_pochi_not_the_config_file():
    env = {"BOT_TOKEN": "1:a", "VID_DOWN_ADMIN_ID": "1", "VID_DOWN_IG_USER_AGENT": "UA/1", "VID_DOWN_TIMEOUT_JOB_S": "1800",
           "VID_DOWN_TIMEOUT_ENGINE_S": "600", "VID_DOWN_IG_DAILY_BUDGET": "25"}
    s = load_settings(env)
    assert s.timeout_job_s == 300                      # an old line in the file doesn't override her
    assert s.ig_daily_budget == 25                     # other settings still come from the file


def test_only_the_boss_settings_stay_in_the_config_file(tmp_path):
    """Token, admin, friends, Instagram user agent and storage places are the boss's; the rest is Pochi's."""
    from vid_down.config import tidy_config_file
    p = tmp_path / "vid-down.env"
    p.write_text("# my config\nBOT_TOKEN=abc\nVID_DOWN_ADMIN_ID=1\nVID_DOWN_ALLOWED_USER_IDS=2,3\n"
                 "VID_DOWN_IG_USER_AGENT=UA/1\nVID_DOWN_DATA_DIR=/data\nVID_DOWN_TIMEOUT_JOB_S=1800\n"
                 "VID_DOWN_IG_DAILY_BUDGET=40\nVID_DOWN_RAM_MARGIN_BYTES=134217728\n", encoding="utf-8")
    assert tidy_config_file(p) == ["VID_DOWN_TIMEOUT_JOB_S", "VID_DOWN_IG_DAILY_BUDGET", "VID_DOWN_RAM_MARGIN_BYTES"]
    text = p.read_text(encoding="utf-8")
    for kept in ("BOT_TOKEN=abc", "VID_DOWN_ADMIN_ID=1", "VID_DOWN_ALLOWED_USER_IDS=2,3", "VID_DOWN_IG_USER_AGENT=UA/1",
                 "VID_DOWN_DATA_DIR=/data", "# my config"):
        assert kept + "\n" in text
    assert "# Pochi uses her own default now: VID_DOWN_TIMEOUT_JOB_S=1800" in text
    assert tidy_config_file(p) == []                   # already tidy: nothing changes
    assert tidy_config_file(tmp_path / "missing.env") == []


def test_the_instagram_user_agent_is_optional():
    s = load_settings({"BOT_TOKEN": "1:a", "VID_DOWN_ADMIN_ID": "1"})
    assert s.ig_user_agent.startswith("Mozilla/5.0")


def test_the_example_config_has_only_the_boss_settings():
    from pathlib import Path
    from vid_down.config import BOSS_KEYS
    keys = {line.split("=", 1)[0] for line in Path("deploy/vid-down.env.example").read_text(encoding="utf-8").splitlines()
            if line and not line.startswith("#")}
    assert keys and keys <= BOSS_KEYS
