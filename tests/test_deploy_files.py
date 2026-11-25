from pathlib import Path

from vid_down.config import env_keys, load_settings, read_env_file

DEPLOY = Path(__file__).resolve().parent.parent / "deploy"


def test_env_example_keys_all_known_and_loadable():
    env = read_env_file(DEPLOY / "vid-down.env.example")
    known = set(env_keys()) | {"VID_DOWN_LOG_LEVEL"}
    assert set(env) <= known, set(env) - known
    dummy = {k: v for k, v in env.items()}
    dummy.update(BOT_TOKEN="1:a", API_ID="1", API_HASH="h", VID_DOWN_ADMIN_ID="1",
                 VID_DOWN_ALLOWED_USER_IDS="2,3", VID_DOWN_IG_USER_AGENT="UA")
    s = load_settings(dummy)
    assert s.ig_daily_budget == 40


def test_units():
    assert "Restart=on-failure" in (DEPLOY / "vid-down.service").read_text()
    api = (DEPLOY / "telegram-bot-api.service").read_text()
    assert "--local" in api and "127.0.0.1" in api
    assert "OnCalendar=" in (DEPLOY / "vid-down-update.timer").read_text()
    assert "size=3G" in (DEPLOY / "fstab.line").read_text()


def test_readme_covers_cutover_and_smoke():
    text = (DEPLOY / "README.md").read_text()
    for needle in ("logOut", "/cookies", "Smoke checklist", "/trim exact", "loginctl enable-linger"):
        assert needle in text, needle
