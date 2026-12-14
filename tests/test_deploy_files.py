from pathlib import Path

from vid_down.config import env_keys, load_settings, read_env_file

DEPLOY = Path(__file__).resolve().parent.parent / "deploy"


def test_env_example_keys_all_known_and_loadable():
    env = read_env_file(DEPLOY / "vid-down.env.example")
    known = set(env_keys()) | {"VID_DOWN_LOG_LEVEL", "VID_DOWN_LOG_STYLE", "VID_DOWN_LOG_COLOR"}
    assert set(env) <= known, set(env) - known
    dummy = {k: v for k, v in env.items()}
    assert "API_ID" not in env and "API_HASH" not in env
    dummy.update(BOT_TOKEN="1:a", VID_DOWN_ADMIN_ID="1",
                 VID_DOWN_ALLOWED_USER_IDS="2,3", VID_DOWN_IG_USER_AGENT="UA")
    s = load_settings(dummy)
    assert s.ig_daily_budget == 40   # Pochi's own default


def test_units():
    unit = (DEPLOY / "vid-down.service").read_text()
    assert "Restart=on-failure" in unit and "telegram-bot-api" not in unit
    assert not (DEPLOY / "telegram-bot-api.service").exists()
    installer = (DEPLOY.parent / "install.sh").read_text()
    assert "tmpfs  $RAM  tmpfs" in installer and "loginctl enable-linger" in installer


def test_readme_covers_cutover_and_smoke():
    text = (DEPLOY / "README.md").read_text()
    for needle in ("/cookies", "Smoke checklist", "/trim exact", "install.sh", "pochi-logs", "50 MB", "20 MB"):
        assert needle in text, needle
    # the local server is optional (🚀 big files, off by default), never part of the normal setup
    assert "logOut" not in text and "Off by default" in text and "1.5 GB" in text
