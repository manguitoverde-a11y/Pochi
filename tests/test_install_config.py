"""The installer's config step: keep the boss's answers, drop everything else, ask only for what's missing."""
from pochi.install import build_config, missing, parse_answers

OLD = """BOT_TOKEN=123:abc
POCHI_ADMIN_ID=111
POCHI_ALLOWED_USER_IDS=222,333
POCHI_IG_USER_AGENT=Mozilla/5.0 (X11) Chrome/131
POCHI_TIMEOUT_JOB_S=1800
POCHI_IG_DAILY_BUDGET=40
# Pochi uses her own default now: POCHI_LOG_LEVEL=INFO
"""


def test_a_reinstall_keeps_the_boss_answers_and_nothing_else():
    answers = parse_answers(OLD)
    assert answers == {"BOT_TOKEN": "123:abc", "POCHI_ADMIN_ID": "111", "POCHI_ALLOWED_USER_IDS": "222,333",
                       "POCHI_IG_USER_AGENT": "Mozilla/5.0 (X11) Chrome/131"}
    assert missing(answers) == []
    text = build_config(answers)
    assert "BOT_TOKEN=123:abc\n" in text and "POCHI_ALLOWED_USER_IDS=222,333\n" in text
    assert "TIMEOUT" not in text and "IG_DAILY_BUDGET" not in text and "LOG_LEVEL" not in text


def test_a_fresh_install_asks_only_for_the_token_and_the_boss_id():
    assert missing({}) == ["BOT_TOKEN", "POCHI_ADMIN_ID"]
    assert missing({"BOT_TOKEN": "1:a"}) == ["POCHI_ADMIN_ID"]


def test_placeholders_from_the_example_count_as_missing():
    assert missing(parse_answers("BOT_TOKEN=123456:replace-me\nPOCHI_ADMIN_ID=111111111\n")) == \
        ["BOT_TOKEN", "POCHI_ADMIN_ID"]


def test_optional_answers_left_out_when_empty():
    text = build_config({"BOT_TOKEN": "1:a", "POCHI_ADMIN_ID": "5", "POCHI_IG_USER_AGENT": ""})
    assert "POCHI_IG_USER_AGENT=" not in text.replace("# POCHI_IG_USER_AGENT=", "")
    assert text.startswith("# Pochi's config")


def test_answers_are_checked():
    from pochi.install import check
    assert check("BOT_TOKEN", "123456789:AAH-abc_DEF") is None
    assert check("BOT_TOKEN", "hello") is not None
    assert check("POCHI_ADMIN_ID", "123456789") is None
    assert check("POCHI_ADMIN_ID", "@someone") is not None


def test_just_installed_marker_is_used_once(tmp_path):
    from pochi.install import take_install_marker
    conf = tmp_path / "pochi.env"
    assert take_install_marker(conf) is False
    (tmp_path / "just-installed").write_text("")
    assert take_install_marker(conf) is True             # → "✅ I'm set up!"
    assert take_install_marker(conf) is False             # only once


def test_installer_and_logs_command_are_valid_bash():
    import subprocess
    for script in ("install.sh", "deploy/pochi-logs"):
        assert subprocess.run(["bash", "-n", script]).returncode == 0, script


def test_config_and_its_backup_are_private(tmp_path, monkeypatch):
    import builtins
    from pochi.install import main
    conf = tmp_path / "pochi.env"
    conf.write_text("BOT_TOKEN=12345678:AAAAAAAAAAAAAAAAAAAA\nPOCHI_ADMIN_ID=5\n", encoding="utf-8")
    conf.chmod(0o644)
    monkeypatch.setattr(builtins, "input", lambda *_: "")          # skip the user-agent question
    assert main(["x", str(conf)]) == 0
    backups = list(tmp_path.glob("pochi.env.before-install-*"))
    assert len(backups) == 1
    assert conf.stat().st_mode & 0o777 == 0o600 and backups[0].stat().st_mode & 0o777 == 0o600


def test_installer_offers_big_files_and_checks_the_numbers(tmp_path, monkeypatch, capsys):
    """🚀 Optional: api_id and api_hash from my.telegram.org. Enter skips; wrong ones are asked again."""
    import builtins
    from pochi.bigfiles import keys_from
    from pochi.install import main
    conf = tmp_path / "pochi.env"
    conf.write_text("BOT_TOKEN=12345678:AAAAAAAAAAAAAAAAAAAA\nPOCHI_ADMIN_ID=5\n", encoding="utf-8")
    answers = iter(["", "1234567", "nope", "0123456789abcdef0123456789abcdef"])   # UA skipped, a typo
    monkeypatch.setattr(builtins, "input", lambda *_: next(answers))
    assert main(["x", str(conf)]) == 0
    assert keys_from(conf) == ("1234567", "0123456789abcdef0123456789abcdef")
    assert "my.telegram.org" in capsys.readouterr().out


def test_installer_big_files_can_be_skipped(tmp_path, monkeypatch):
    import builtins
    from pochi.install import main
    conf = tmp_path / "pochi.env"
    conf.write_text("BOT_TOKEN=12345678:AAAAAAAAAAAAAAAAAAAA\nPOCHI_ADMIN_ID=5\n", encoding="utf-8")
    monkeypatch.setattr(builtins, "input", lambda *_: "")
    assert main(["x", str(conf)]) == 0
    assert "TELEGRAM_API" not in conf.read_text()


def _run_one_line(text, tty):
    """Runs the installer's one_line helper on its own, as if its output were a terminal or not."""
    import re
    import subprocess
    from pathlib import Path
    src = Path(__file__).parent.parent.joinpath("install.sh").read_text()
    fn = re.search(r"^one_line\(\) \{.*?^\}", src, re.S | re.M).group(0)
    return subprocess.run(["bash", "-c", fn + "\none_line"], input=text.encode(), capture_output=True,
                          env={"PATH": "/usr/bin:/bin", "POCHI_TTY": tty}).stdout.decode()   # bytes: keep the \r


def test_package_progress_rewrites_one_line_on_a_screen():
    out = _run_one_line("   · Unpacking ffmpeg\n   · Setting up ffmpeg\n", "1")
    assert out.count("\n") == 1 and out.count("\r") == 2 and out.endswith("Setting up ffmpeg\n")


def test_package_progress_keeps_every_line_when_not_on_a_screen():
    assert _run_one_line("   · a\n   · b\n", "0") == "   · a\n   · b\n"
