"""Typed settings loaded from environment variables. No side effects at import."""
from __future__ import annotations

import dataclasses
from dataclasses import dataclass, field
from pathlib import Path
from typing import Mapping


class ConfigError(Exception):
    pass


def _home() -> Path:
    return Path.home()


DEFAULT_USER_AGENT = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) "
                      "Chrome/131.0.0.0 Safari/537.36")


OLD_PREFIX = "VID_DOWN_"      # setting names from before the rename: still read, the installer renames them
OLD_RAM = Path("/mnt/vid-down-ram")
NEW_RAM = Path("/mnt/pochi-ram")


DEFAULT_CONFIG = "~/.config/pochi/pochi.env"
OLD_CONFIG = "~/.config/vid-down/vid-down.env"   # before the rename, until the installer moves it


def config_path() -> Path:
    import os
    chosen = os.environ.get("POCHI_CONFIG") or os.environ.get("VID_DOWN_CONFIG")
    if chosen:
        return Path(chosen).expanduser()
    new, old = Path(DEFAULT_CONFIG).expanduser(), Path(OLD_CONFIG).expanduser()
    return old if old.exists() and not new.exists() else new


def legacy_layout(config: Path, code_dir: Path) -> bool:
    """Still set up under the old vid-down name (the installer moves it in one go)."""
    return "vid-down" in str(config) or Path(code_dir).name == "vid-down"


def default_data_dir(home: Path | None = None) -> Path:
    """~/.local/share/pochi, or the old vid-down folder until the installer moves it."""
    home = home or _home()
    new, old = home / ".local/share/pochi", home / ".local/share/vid-down"
    return old if old.is_dir() and not new.exists() else new


def default_ram(new: Path = NEW_RAM, old: Path = OLD_RAM) -> Path:
    """The RAM disk: /mnt/pochi-ram, or the old one until the installer makes the new one."""
    return old if old.is_dir() and not new.is_dir() else new


def adopt_old_db(data_dir: Path) -> bool:
    """vid-down.db → pochi.db (with its -wal/-shm), before it's opened. Never over a newer pochi.db."""
    old, new = Path(data_dir) / "vid-down.db", Path(data_dir) / "pochi.db"
    if not old.exists() or new.exists():
        return False
    for suffix in ("-wal", "-shm", ""):
        src = old.with_name(old.name + suffix)
        if src.exists():
            src.rename(new.with_name(new.name + suffix))
    return True


@dataclass(frozen=True)
class Settings:
    bot_token: str
    admin_id: int
    ig_user_agent: str = DEFAULT_USER_AGENT   # should match the browser the Instagram cookies came from
    allowed_user_ids: frozenset = frozenset()
    data_dir: Path = field(default_factory=default_data_dir)
    ram_scratch: Path = field(default_factory=default_ram)
    overflow_dir: Path | None = None
    ram_margin_bytes: int = 256 * 1024 * 1024
    max_upload_bytes: int = 50_000_000     # Telegram cloud Bot API: bots send files up to 50 MB
    max_download_bytes: int = 20_000_000   # ...and download (for /trim, /convert) up to 20 MB
    max_fetch_bytes: int = 1024 * 1024 * 1024    # never download more than 1 GB from a site
    compress_min_video_kbps: int = 150           # below this a compressed video is unwatchable: refuse instead
    ig_min_gap_s: float = 60.0
    ig_max_gap_s: float = 180.0
    ig_daily_budget: int = 40
    ig_cooldown_min_s: float = 1800.0
    ig_cooldown_max_s: float = 3600.0
    ig_cooldown_cap_s: float = 43200.0
    timeout_engine_s: float = 600.0
    timeout_probe_s: float = 30.0
    timeout_remux_s: float = 300.0
    timeout_reencode_min_s: float = 600.0
    timeout_send_s: float = 600.0
    timeout_job_s: float = 300.0             # 5 minutes per job (queue time doesn't count)...
    timeout_compress_extra_s: float = 900.0  # ...+15 minutes once it starts squishing a big video
    timeout_live_extra_s: float = 600.0      # /live: the recording time + 10 minutes
    cleanup_after_s: float = 60.0            # commands, replies, failed downloads and update notices vanish after this
    cookie_warn_days: int = 7
    cache_enabled: bool = True
    # ⚙️ the settings screen (a Telegram Mini App on GitHub Pages); empty = only the button menu
    webapp_url: str = "https://manguitoverde-a11y.github.io/Pochi/"
    # 🚀 big files (Pochi's own Telegram server, switched on from the Boss page)
    big_files: bool = False
    squeeze_to_bytes: int = 50_000_000       # compressing aims for ~40 MB of this (WhatsApp-friendly)
    squeeze_under_bytes: int = 150_000_000   # big mode: only videos up to this size...
    squeeze_max_s: float = 300.0             # ...and this long get squeezed; the rest go as they are
    whatsapp_bytes: int = 64_000_000         # over this, WhatsApp only takes it as a Document

    def __post_init__(self) -> None:
        if self.overflow_dir is None:
            object.__setattr__(self, "overflow_dir", self.data_dir / "overflow")

    @property
    def secrets_dir(self) -> Path:
        return self.data_dir / "secrets"

    @property
    def db_path(self) -> Path:
        return self.data_dir / "pochi.db"

    @property
    def ig_cookies(self) -> Path:
        return self.secrets_dir / "instagram.cookies.txt"

    @property
    def x_cookies(self) -> Path:
        return self.secrets_dir / "x.cookies.txt"

    @property
    def reddit_cookies(self) -> Path:
        return self.secrets_dir / "reddit.cookies.txt"

    def cookie_path(self, site: str) -> Path:
        return self.secrets_dir / f"{site}.cookies.txt"


_UNPREFIXED = {"bot_token": "BOT_TOKEN"}
_REQUIRED = ("bot_token", "admin_id")
# What only the boss can know (and where the data lives). Everything else in the config file is old:
# Pochi uses her own defaults and comments those lines out at startup.
_BOSS = ("ADMIN_ID", "ALLOWED_USER_IDS", "IG_USER_AGENT", "DATA_DIR", "OVERFLOW_DIR")
BOSS_KEYS = frozenset({"BOT_TOKEN", "TELEGRAM_API_ID", "TELEGRAM_API_HASH"}   # 🚀 big files (my.telegram.org)
                      | {"POCHI_" + k for k in _BOSS}
                      | {OLD_PREFIX + k for k in _BOSS})   # old names, until the installer renames them


BIG_MAX_BYTES = 1_500_000_000   # big files: the most Pochi sends (Telegram allows 2000 MB)


def big_settings(s: "Settings") -> "Settings":
    """The same settings with big files on: send and receive up to 1.5 GB."""
    return dataclasses.replace(s, big_files=True, max_upload_bytes=BIG_MAX_BYTES,
                               max_download_bytes=BIG_MAX_BYTES,
                               max_fetch_bytes=max(s.max_fetch_bytes, int(BIG_MAX_BYTES * 1.1)))


def env_key(name: str) -> str:
    return _UNPREFIXED.get(name, "POCHI_" + name.upper())


def env_keys() -> list[str]:
    return [env_key(f.name) for f in dataclasses.fields(Settings)]


def _convert(name: str, typ: str, raw: str):
    raw = raw.strip()
    if name == "allowed_user_ids":
        return frozenset(int(x) for x in raw.replace(" ", "").split(",") if x)
    if typ in ("int",):
        return int(raw)
    if typ in ("float",):
        return float(raw)
    if typ in ("bool",):
        return raw.lower() in ("1", "true", "yes", "on")
    if "Path" in typ:
        return Path(raw).expanduser()
    return raw


MANAGED_PREFIX = "POCHI_TIMEOUT_"   # time limits: Pochi manages these herself, the config file can't override them


def _get(env: Mapping[str, str], key: str) -> str:
    """A setting by its name, or by its old (vid-down) name."""
    value = env.get(key, "").strip()
    if not value and key.startswith("POCHI_"):
        value = env.get(OLD_PREFIX + key.removeprefix("POCHI_"), "").strip()
    return value


def load_settings(env: Mapping[str, str]) -> Settings:
    missing = [env_key(n) for n in _REQUIRED if not _get(env, env_key(n))]
    if missing:
        raise ConfigError("Missing required settings: " + ", ".join(missing))
    kwargs = {}
    for f in dataclasses.fields(Settings):
        key = env_key(f.name)
        if key.startswith(MANAGED_PREFIX):
            continue
        if not env.get(key, "").strip() and key.startswith("POCHI_"):
            key = OLD_PREFIX + key.removeprefix("POCHI_")   # a setting under the old name
        if key in env and env[key].strip() != "":
            try:
                kwargs[f.name] = _convert(f.name, str(f.type), env[key])
            except ValueError as e:
                raise ConfigError(f"Bad value for {key}: {e}") from None
    kwargs["allowed_user_ids"] = frozenset(kwargs.get("allowed_user_ids", frozenset())) | {kwargs["admin_id"]}
    return Settings(**kwargs)


def tidy_config_file(path: Path) -> list[str]:
    """Keep only the boss's settings (BOSS_KEYS); comment out the rest so Pochi's defaults apply. Returns the names."""
    path = Path(path)
    if not path.exists():
        return []
    changed, out = [], []
    for line in path.read_text(encoding="utf-8").splitlines(keepends=True):
        key = line.split("=", 1)[0].strip()
        if "=" in line and not key.startswith("#") and key and key not in BOSS_KEYS:
            changed.append(key)
            out.append("# Pochi uses her own default now: " + line.lstrip())
        else:
            out.append(line)
    if changed:
        path.write_text("".join(out), encoding="utf-8")
    return changed


def read_env_file(path: Path) -> dict[str, str]:
    out: dict[str, str] = {}
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        v = v.strip()
        if len(v) >= 2 and v[0] == v[-1] and v[0] in "\"'":
            v = v[1:-1]
        out[k.strip()] = v
    return out
