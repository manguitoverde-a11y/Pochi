"""Pochi's profile and '/' menus, which the bot sets itself at startup (Telegram's limits checked here)."""
import re
from pathlib import Path

from pochi.bot.identity import ADMIN_COMMANDS, DESCRIPTION, NAME, SHORT_DESCRIPTION, USER_COMMANDS

ROUTES = "".join(p.read_text() for p in Path("pochi/bot").glob("routes_*.py"))


def test_telegram_limits():
    assert 0 < len(NAME) <= 64
    assert len(SHORT_DESCRIPTION) <= 120
    assert len(DESCRIPTION) <= 512
    for cmd, desc in USER_COMMANDS + ADMIN_COMMANDS:
        assert re.fullmatch(r"[a-z0-9_]{1,32}", cmd) and 0 < len(desc) <= 256


def test_boss_menu_is_the_user_menu_plus_boss_commands():
    users = [c for c, _ in USER_COMMANDS]
    boss = [c for c, _ in ADMIN_COMMANDS]
    assert boss[:len(users)] == users
    assert set(boss) - set(users) == {"users", "update", "cookies", "seedr", "opensubs", "backup"}
    assert set(users) == {"start", "help", "settings", "info", "status", "audio", "live", "trim", "convert", "subs"}


def test_every_boss_command_is_in_the_boss_help():
    """🗂️ Out of the short "/" menu doesn't mean lost: each one is on a 👑 Boss help page."""
    from pochi.text import messages as M
    every = M.help_text(is_admin=True)
    for cmd in ("users", "adduser", "removeuser", "channel", "cookies", "update", "perf", "report", "backup",
                "label", "pfp", "seedr", "opensubs", "livestop", "subs", "phrases", "aimodel"):
        assert f"/{cmd}" in every, cmd


def test_every_menu_command_exists():
    for cmd, _ in ADMIN_COMMANDS:
        if cmd == "start":
            assert "CommandStart()" in ROUTES
        elif cmd in ("trim", "convert", "audio", "subs"):
            from pochi.bot.parsing import parse_media_command
            assert parse_media_command(f"/{cmd}")[0] == cmd
        else:
            assert re.search(rf'Command\("{cmd}"[,)]', ROUTES), cmd


def test_old_v1_command_names_still_work():
    assert re.search(r'Command\("info", "stats"\)', ROUTES) and re.search(r'Command\("help", "commands"\)', ROUTES)


def test_her_profile_and_menu_follow_the_bosss_language(monkeypatch):
    from pochi.bot import identity
    from pochi.text import messages as M
    monkeypatch.setattr(M, "language", "es")
    assert identity.DESCRIPTION.startswith("holiii, soy pochi") and len(identity.SHORT_DESCRIPTION) <= 120
    assert ("trim", "cortar un video ✂️") in identity.USER_COMMANDS
    assert [c for c, _ in identity.USER_COMMANDS] == [c for c, _ in USER_COMMANDS]   # same commands, new words
    assert ("update", "get the newest me 🔄") in identity.ADMIN_COMMANDS                  # boss tools stay English


def test_switching_the_language_republishes_the_profile():
    src = Path("pochi/app.py").read_text()
    assert "app.on_language" in src and "apply_identity" in src.split("app.on_language", 1)[1][:200]


def test_discord_moved_to_its_own_home():
    """🎮 Pochi on Discord lives in her own repo now (Pochi-Discord): nothing Discord is left here."""
    import importlib.util
    assert importlib.util.find_spec("pochi.discord") is None
