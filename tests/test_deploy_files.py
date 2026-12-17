from pathlib import Path

from pochi.config import env_keys, load_settings, read_env_file

DEPLOY = Path(__file__).resolve().parent.parent / "deploy"


def test_env_example_keys_all_known_and_loadable():
    env = read_env_file(DEPLOY / "pochi.env.example")
    known = set(env_keys()) | {"POCHI_LOG_LEVEL", "POCHI_LOG_STYLE", "POCHI_LOG_COLOR"}
    assert set(env) <= known, set(env) - known
    dummy = {k: v for k, v in env.items()}
    assert "API_ID" not in env and "API_HASH" not in env
    dummy.update(BOT_TOKEN="1:a", POCHI_ADMIN_ID="1",
                 POCHI_ALLOWED_USER_IDS="2,3", POCHI_IG_USER_AGENT="UA")
    s = load_settings(dummy)
    assert s.ig_daily_budget == 40   # Pochi's own default


def test_units():
    unit = (DEPLOY / "pochi.service").read_text()
    assert "Restart=on-failure" in unit and "telegram-bot-api" not in unit
    assert not (DEPLOY / "telegram-bot-api.service").exists()
    installer = (DEPLOY.parent / "install.sh").read_text()
    assert "tmpfs  $RAM  tmpfs" in installer and "loginctl enable-linger" in installer


def test_readme_covers_cutover_and_smoke():
    text = (DEPLOY / "README.md").read_text()
    for needle in ("/cookies", "Smoke checklist", "/trim exact", "install.sh", "pochi-logs", "50 MB", "20 MB"):
        assert needle in text, needle
    # the local server is optional (🚀 big files, off by default), never part of the normal setup
    assert "logOut" not in text and "Off by default" in text and "1.8 GB" in text
