"""🚀 Big files: Pochi's own Telegram server lets her send up to 2 GB.
Short videos are still squeezed to 40 MB (WhatsApp-friendly); long or huge ones go as they are."""
import pytest

from pochi.config import Settings, big_settings
from pochi.engines.ytdlp import fit_selector
from pochi.processors.telegram_ready import size_plan

MB = 1_000_000


def normal():
    return Settings(bot_token="1:x", admin_id=1)


def big():
    return big_settings(normal())


def test_big_mode_raises_the_limits_but_keeps_the_squeeze_size():
    s = big()
    assert s.big_files and s.max_upload_bytes == 2000 * MB and s.max_download_bytes == 2000 * MB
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
    (1600 * MB, 600, "send"),
    (1_941_000_000, 600, "send"),     # the 1.7 GB torrent that came out at 1851 MB: fits the 2 GB cap now
    (2_000_000_001, 600, "too_big"),  # over 2 GB, Seedr's limit too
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
    from pochi.text import messages as M
    for persona in M.ORDER:
        with M.speaking(persona):
            assert len(M.WHATSAPP_INFO) <= 200, persona
            assert "Document" in M.WHATSAPP_INFO


def test_big_uploads_get_more_time():
    from pochi.delivery.telegram import send_timeout
    s = normal()
    assert send_timeout(s, 40 * MB) == s.timeout_send_s          # small: the usual 10 minutes
    assert send_timeout(s, 1500 * MB) >= 1500 * MB / 150_000     # 1.5 GB even on a slow upload (~1.2 Mbps)


# ---- the server and the switch -------------------------------------------------------------------------
import os  # noqa: E402

from fakes import FakeRunner  # noqa: E402
from pochi.bigfiles import (BigFiles, LocalServer, big_startup, build_percent, keys_from,  # noqa: E402
                               parse_keys, save_keys, unit_text)
from pochi.storage.db import Database  # noqa: E402

HASH = "0123456789abcdef0123456789abcdef"


@pytest.fixture
async def db(tmp_path):
    d = await Database.open(tmp_path / "b.db")
    yield d
    await d.close()


def test_keys_from_the_boss_message():
    assert parse_keys(f"1234567 {HASH}") == ("1234567", HASH)
    assert parse_keys(f"  1234567\n{HASH.upper()} ") == ("1234567", HASH)
    assert parse_keys("hello there") is None
    assert parse_keys(f"12 {HASH}") is None            # api_id is longer than that
    assert parse_keys("1234567 notahash") is None


def test_keys_are_saved_privately_and_replace_old_ones(tmp_path):
    cfg = tmp_path / "pochi.env"
    cfg.write_text("BOT_TOKEN=1:x\nTELEGRAM_API_ID=1\n")
    save_keys(cfg, "1234567", HASH)
    text = cfg.read_text()
    assert "BOT_TOKEN=1:x" in text and text.count("TELEGRAM_API_ID") == 1
    assert keys_from(cfg) == ("1234567", HASH)
    assert (cfg.stat().st_mode & 0o777) == 0o600
    assert keys_from(tmp_path / "missing.env") is None


def test_the_keys_survive_pochis_config_tidy(tmp_path):
    from pochi.config import tidy_config_file
    cfg = tmp_path / "pochi.env"
    save_keys(cfg, "1234567", HASH)
    assert tidy_config_file(cfg) == [] and keys_from(cfg) == ("1234567", HASH)


def test_build_progress_from_cmake():
    assert build_percent("[ 45%] Building CXX object td/CMakeFiles/tdcore.dir/x.cpp.o") == 45
    assert build_percent("[100%] Linking CXX executable telegram-bot-api") == 100
    assert build_percent("-- Configuring done") is None


def test_the_server_only_listens_on_the_pi_itself(tmp_path):
    text = unit_text(tmp_path / "bin/telegram-bot-api", tmp_path / "pochi.env", tmp_path / "bot-api")
    assert "--local" in text and "--http-ip-address=127.0.0.1" in text and "--http-port=8081" in text
    assert f"EnvironmentFile={tmp_path / 'pochi.env'}" in text
    assert HASH not in text and "WantedBy=default.target" in text


def server(tmp_path, runner=None, which=lambda name: f"/usr/bin/{name}"):
    return LocalServer(runner or FakeRunner(), home=tmp_path / "home", data_dir=tmp_path / "data",
                       config_path=tmp_path / "pochi.env", which=which, headers=())


def test_missing_build_tools_are_named(tmp_path):
    s = server(tmp_path, which=lambda name: None if name in ("cmake", "gperf") else "/usr/bin/x")
    assert s.missing() == ["cmake", "gperf"]
    assert server(tmp_path).missing() == []


@pytest.mark.anyio
async def test_start_writes_the_service_and_starts_it(tmp_path):
    runner = FakeRunner()
    s = server(tmp_path, runner)
    await s.start()
    assert s.unit_path.exists() and (tmp_path / "data/bot-api").is_dir()
    cmds = [" ".join(c) for c in runner.calls]
    assert "systemctl --user daemon-reload" in cmds
    assert "systemctl --user enable --now pochi-bigfiles.service" in cmds
    await s.stop()
    assert " ".join(runner.calls[-1]) == "systemctl --user disable --now pochi-bigfiles.service"


def test_tidy_removes_old_media_but_never_the_servers_own_files(tmp_path):
    s = server(tmp_path)
    bot = tmp_path / "data/bot-api/123:abc"
    (bot / "videos").mkdir(parents=True)
    (tmp_path / "data/bot-api/tmp").mkdir()
    old, new = bot / "videos/old.mp4", bot / "videos/new.mp4"
    keep, tmp = bot / "td.binlog", tmp_path / "data/bot-api/tmp/up.part"
    for f in (old, new, keep, tmp):
        f.write_bytes(b"x")
    for f in (old, keep, tmp):
        os.utime(f, (1000, 1000))
    assert s.tidy(now=1000 + 2 * 86400) == 2
    assert not old.exists() and not tmp.exists() and new.exists() and keep.exists()


class Ops:
    """The Telegram side: logging out, restarting Pochi, telling the boss."""
    def __init__(self):
        self.log = []

    async def log_out(self):
        self.log.append("log_out")

    def restart(self):
        self.log.append("restart")

    async def notify(self, text):
        self.log.append(("tell", text))


class FakeServer:
    def __init__(self, installed=True, missing=(), ready=True):
        self._installed, self._missing, self._ready = installed, list(missing), ready
        self.log = []

    def installed(self):
        return self._installed

    def missing(self):
        return self._missing

    async def build(self, progress):
        self.log.append("build")
        await progress(50)
        self._installed = True

    async def start(self):
        self.log.append("start")

    async def stop(self):
        self.log.append("stop")

    async def ready(self):
        return self._ready


class Clock:
    now = 10_000.0

    def __call__(self):
        return self.now


def switch(db, tmp_path, srv=None, keys=True, clock=None):
    cfg = tmp_path / "pochi.env"
    if keys:
        save_keys(cfg, "1234567", HASH)
    ops = Ops()
    return BigFiles(db, srv or FakeServer(), cfg, log_out=ops.log_out, restart=ops.restart, notify=ops.notify,
                    clock=clock or Clock()), ops


@pytest.mark.anyio
async def test_turning_on_needs_the_two_numbers_first(db, tmp_path):
    big, ops = switch(db, tmp_path, keys=False)
    assert await big.turn_on() == "keys" and ops.log == []


@pytest.mark.anyio
async def test_turning_on_names_missing_tools(db, tmp_path):
    big, ops = switch(db, tmp_path, FakeServer(installed=False, missing=["cmake"]))
    assert await big.turn_on() == "tools" and big.state == "off"


@pytest.mark.anyio
async def test_turning_on_starts_the_server_logs_out_of_the_cloud_and_restarts(db, tmp_path):
    srv = FakeServer()
    big, ops = switch(db, tmp_path, srv)
    assert await big.turn_on() == "switching"
    await big.wait()
    assert srv.log == ["start"] and ops.log == ["log_out", "restart"]
    assert await db.kv_get("big") == "1"


@pytest.mark.anyio
async def test_first_time_it_builds_with_progress_then_switches(db, tmp_path):
    srv = FakeServer(installed=False)
    big, ops = switch(db, tmp_path, srv)
    seen = []

    async def progress(pct):
        seen.append(pct)
    assert await big.turn_on(progress) == "building" and big.state == "building"
    await big.wait()
    assert srv.log == ["build", "start"] and seen == [50] and ops.log == ["log_out", "restart"]


@pytest.mark.anyio
async def test_a_server_that_wont_answer_leaves_pochi_on_normal(db, tmp_path):
    srv = FakeServer(ready=False)
    big, ops = switch(db, tmp_path, srv)
    await big.turn_on()
    await big.wait()
    assert srv.log == ["start", "stop"] and "log_out" not in ops.log and "restart" not in ops.log
    assert any("api_id" in x[1] for x in ops.log if isinstance(x, tuple))
    assert await db.kv_get("big") != "1" and big.state == "off"


@pytest.mark.anyio
async def test_turning_off_waits_out_telegrams_10_minutes(db, tmp_path):
    clock = Clock()
    srv = FakeServer()
    big, ops = switch(db, tmp_path, srv, clock=clock)
    await big.turn_on()
    await big.wait()
    clock.now += 4 * 60                         # on for 4 minutes
    assert big.wait_minutes(await db.kv_get("big_out_at")) == 6
    assert await big.turn_off() == 6
    assert srv.log[-1] == "stop" and ops.log[-2:] == ["log_out", "restart"]
    start = await big_startup(db, srv, clock)
    assert not start.local and start.wait_s == 6 * 60 and start.news == "off"
    clock.now += 20 * 60
    assert big.wait_minutes(await db.kv_get("big_out_at")) == 0  # after 10 minutes: no wait at all


@pytest.mark.anyio
async def test_startup_in_big_mode_uses_the_local_server(db, tmp_path):
    big, ops = switch(db, tmp_path)
    await big.turn_on()
    await big.wait()
    start = await big_startup(db, FakeServer(), Clock())
    assert start.local and start.wait_s == 0 and start.news == "on"
    again = await big_startup(db, FakeServer(), Clock())
    assert again.local and again.news is None          # the news is told once


@pytest.mark.anyio
async def test_startup_falls_back_to_normal_if_the_server_died(db, tmp_path):
    clock = Clock()
    big, ops = switch(db, tmp_path, clock=clock)
    await big.turn_on()
    await big.wait()
    clock.now += 3600
    start = await big_startup(db, FakeServer(ready=False), clock)
    assert not start.local and start.news == "failed" and start.wait_s == 0
    assert await db.kv_get("big") == "0"



@pytest.mark.anyio
async def test_a_new_pi_without_the_server_skips_it_right_away(db, tmp_path):
    """A backup from a Pi with big files on, restored on a fresh Pi: no server there yet. Don't try to
    start it (systemd would fail over and over); go normal at once and tell the boss how to switch back."""
    from pochi.bigfiles import NEWS
    await db.kv_set("big", "1")
    srv = FakeServer(installed=False)
    start = await big_startup(db, srv, Clock())
    assert not start.local and start.news == "missing" and start.wait_s == 0
    assert "start" not in srv.log and await db.kv_get("big") == "0"
    assert "/settings" in NEWS["missing"] and "🚀" in NEWS["missing"]


# ---- the Boss page -------------------------------------------------------------------------------------
from pochi.bot.prefs import big_confirm_off, big_confirm_on, boss_view  # noqa: E402


def _fits(text):
    assert not [ln for ln in text.splitlines() if len(ln) > 34], text


def test_boss_page_has_the_big_files_row():
    for state, mark in (("off", "⚪"), ("building", "⏳"), ("on", "🟢")):
        text, rows = boss_view(40, 3, big=state)
        assert (f"🚀 Big files  {mark}", "big:ask") in [b for r in rows for b in r]
    assert "50 MB" in boss_view(40, 3, big="off")[0] and "2 GB" in boss_view(40, 3, big="on")[0]


def test_turning_on_asks_first_with_a_warning():
    text, rows = big_confirm_on()
    _fits(text)
    assert "⚠️" in text and "2 GB" in text and "30" in text
    assert rows == [[("✅ Yes, turn on", "big:on"), ("❌ Cancel", "big:cancel")]]


def test_turning_off_asks_first_and_says_how_long_the_pause_is():
    text, rows = big_confirm_off(6)
    _fits(text)
    assert "6 min" in text and "⚠️" in text and "50 MB" in text
    assert rows == [[("⬇️ Yes, turn off", "big:off"), ("Keep it on", "big:cancel")]]
    assert "pause" not in big_confirm_off(0)[0]


def test_boss_messages_fit_a_phone():
    import pochi.bigfiles as BF
    for text in (BF.ASK_KEYS, BF.KEYS_SAVED, BF.NEEDS_TOOLS.format(apt="sudo apt install …"),
                 BF.BUILDING.format(pct=45, bar=BF.bar(45)), BF.SWITCHING_ON, BF.SWITCHING_OFF.format(mins=6),
                 BF.SWITCHING_OFF_NOW, BF.NOT_READY, BF.BUILD_FAILED.format(why="x"), *BF.NEWS.values()):
        _fits(text)


@pytest.mark.anyio
async def test_the_build_shows_every_step_in_the_logs(tmp_path, caplog):
    """pochi-logs: the 30-60 minute first build shouldn't look frozen."""
    import logging
    from pochi.engines.runner import RunResult

    class Runner:
        async def run(self, argv, *, timeout, stage, cwd=None, on_output=None):
            if on_output is not None:                              # cmake --build
                for pct in (3, 10, 14, 27, 50, 99, 100):
                    await on_output(f"[{pct:3d}%] Building CXX object x.o")
                s.binary.parent.mkdir(parents=True, exist_ok=True)
                s.binary.write_text("bin")
            return RunResult(0, "", "")
    s = server(tmp_path, runner=Runner())

    async def progress(pct):
        pass
    with caplog.at_level(logging.INFO, logger="pochi.bigfiles"):
        await s.build(progress)
    logs = [r.getMessage() for r in caplog.records]
    assert "Big files: step 1 of 3, downloading the server's source code" in logs
    assert "Big files: step 2 of 3, preparing the build" in logs
    assert "Big files: step 3 of 3, building (30-60 min on a Pi 5)" in logs
    built = [m for m in logs if m.startswith("Big files: building ")]
    assert built == ["Big files: building 10%", "Big files: building 20%", "Big files: building 50%",
                     "Big files: building 90%", "Big files: building 100%"]
    assert "Big files: server built" in logs
    assert all(m.isascii() for m in logs)
