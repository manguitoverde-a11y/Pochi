"""vid-down → Pochi. A Pi still set up under the old name keeps working after /update (old service, old
folders, old setting names) until the installer moves everything once."""
import os
import subprocess
import sys
from pathlib import Path

import pytest

from pochi import config as C


def test_the_old_service_still_starts_her():
    """The old service runs `python -m vid_down`: that must still find Pochi."""
    out = subprocess.run([sys.executable, "-c", "import vid_down.__main__"], capture_output=True, text=True,
                         env={**os.environ, "POCHI_SHIM_DRY_RUN": "1"}, cwd=Path(__file__).parent.parent)
    assert out.returncode == 0, out.stderr


def test_new_setting_names_with_the_old_ones_still_read():
    s = C.load_settings({"BOT_TOKEN": "1:x", "POCHI_ADMIN_ID": "5"})
    assert s.admin_id == 5
    old = C.load_settings({"BOT_TOKEN": "1:x", "VID_DOWN_ADMIN_ID": "7", "VID_DOWN_ALLOWED_USER_IDS": "8,9"})
    assert old.admin_id == 7 and old.allowed_user_ids == {7, 8, 9}
    both = C.load_settings({"BOT_TOKEN": "1:x", "POCHI_ADMIN_ID": "5", "VID_DOWN_ADMIN_ID": "7"})
    assert both.admin_id == 5                                  # the new name wins
    managed = C.load_settings({"BOT_TOKEN": "1:x", "POCHI_ADMIN_ID": "5", "VID_DOWN_TIMEOUT_JOB_S": "1"})
    assert managed.timeout_job_s == C.Settings(bot_token="x", admin_id=1).timeout_job_s


def test_old_setting_lines_survive_the_tidy_until_the_installer_renames_them(tmp_path):
    cfg = tmp_path / "x.env"
    cfg.write_text("BOT_TOKEN=1:x\nVID_DOWN_ADMIN_ID=5\nPOCHI_ALLOWED_USER_IDS=6\nVID_DOWN_LOG_LEVEL=DEBUG\n")
    assert C.tidy_config_file(cfg) == ["VID_DOWN_LOG_LEVEL"]


def test_old_folders_are_used_until_they_are_moved(tmp_path):
    home = tmp_path
    assert C.default_data_dir(home) == home / ".local/share/pochi"
    (home / ".local/share/vid-down").mkdir(parents=True)
    assert C.default_data_dir(home) == home / ".local/share/vid-down"
    (home / ".local/share/pochi").mkdir(parents=True)
    assert C.default_data_dir(home) == home / ".local/share/pochi"


def test_the_old_ram_disk_is_used_until_the_installer_makes_the_new_one(tmp_path):
    new, old = tmp_path / "pochi-ram", tmp_path / "vid-down-ram"
    assert C.default_ram(new, old) == new
    old.mkdir()
    assert C.default_ram(new, old) == old
    new.mkdir()
    assert C.default_ram(new, old) == new


def test_the_old_database_gets_the_new_name(tmp_path):
    for suffix in ("", "-wal", "-shm"):
        (tmp_path / f"vid-down.db{suffix}").write_text("x")
    assert C.adopt_old_db(tmp_path) is True
    assert (tmp_path / "pochi.db").exists() and (tmp_path / "pochi.db-wal").exists()
    assert not (tmp_path / "vid-down.db").exists()
    assert C.adopt_old_db(tmp_path) is False                  # nothing left to do


def test_a_new_database_is_never_replaced_by_an_old_one(tmp_path):
    (tmp_path / "pochi.db").write_text("new")
    (tmp_path / "vid-down.db").write_text("old")
    assert C.adopt_old_db(tmp_path) is False and (tmp_path / "pochi.db").read_text() == "new"


def test_config_file_new_then_old(tmp_path, monkeypatch):
    from pochi.config import config_path
    monkeypatch.delenv("POCHI_CONFIG", raising=False)
    monkeypatch.delenv("VID_DOWN_CONFIG", raising=False)
    monkeypatch.setenv("HOME", str(tmp_path))
    assert config_path() == tmp_path / ".config/pochi/pochi.env"
    old = tmp_path / ".config/vid-down/vid-down.env"
    old.parent.mkdir(parents=True)
    old.write_text("BOT_TOKEN=1:x\n")
    assert config_path() == old
    monkeypatch.setenv("POCHI_CONFIG", str(tmp_path / "mine.env"))
    assert config_path() == tmp_path / "mine.env"


def test_legacy_layout_is_spotted(tmp_path):
    from pochi.config import legacy_layout
    assert legacy_layout(tmp_path / ".config/vid-down/vid-down.env", tmp_path / "pochi")
    assert legacy_layout(tmp_path / ".config/pochi/pochi.env", tmp_path / "vid-down")
    assert not legacy_layout(tmp_path / ".config/pochi/pochi.env", tmp_path / "pochi")


def test_installer_renames_old_setting_names():
    from pochi.install import build_config, parse_answers
    answers = parse_answers("BOT_TOKEN=12345678:AAAAAAAAAAAAAAAAAAAA\nVID_DOWN_ADMIN_ID=5\nVID_DOWN_DATA_DIR=/x\n")
    assert answers == {"BOT_TOKEN": "12345678:AAAAAAAAAAAAAAAAAAAA", "POCHI_ADMIN_ID": "5", "POCHI_DATA_DIR": "/x"}
    assert "VID_DOWN" not in build_config(answers)


def test_installer_moves_the_old_setup():
    text = (Path(__file__).parent.parent / "install.sh").read_text()
    for old in ("$HOME/vid-down", ".config/vid-down", ".local/share/vid-down", "/mnt/vid-down-ram",
                "vid-down.service"):
        assert old in text, old
    assert "python3 -m venv --clear" in text


def test_logs_show_both_the_old_and_new_service():
    text = (Path(__file__).parent.parent / "deploy/pochi-logs").read_text()
    assert "pochi.service" in text and "vid-down.service" in text


@pytest.mark.anyio
async def test_server_restarts_when_its_paths_change(tmp_path):
    from fakes import FakeRunner
    from pochi.bigfiles import LocalServer
    runner = FakeRunner()
    s = LocalServer(runner, home=tmp_path, data_dir=tmp_path / "a", config_path=tmp_path / "c.env",
                    which=lambda n: "/x", headers=())
    await s.start()
    await s.start()                                            # same paths: leave it running
    assert not any("restart" in c for c in runner.calls)
    s2 = LocalServer(runner, home=tmp_path, data_dir=tmp_path / "b", config_path=tmp_path / "c.env",
                     which=lambda n: "/x", headers=())
    await s2.start()                                           # moved: restart with the new paths
    assert runner.calls[-1] == ["systemctl", "--user", "restart", "pochi-bigfiles.service"]
