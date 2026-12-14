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


@dataclass(frozen=True)
class Settings:
    bot_token: str
    admin_id: int
    ig_user_agent: str = DEFAULT_USER_AGENT   # should match the browser the Instagram cookies came from
    allowed_user_ids: frozenset = frozenset()
    data_dir: Path = field(default_factory=lambda: _home() / ".local/share/vid-down")
    ram_scratch: Path = Path("/mnt/vid-down-ram")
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
        return self.data_dir / "vid-down.db"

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
BOSS_KEYS = frozenset({"BOT_TOKEN", "VID_DOWN_ADMIN_ID", "VID_DOWN_ALLOWED_USER_IDS", "VID_DOWN_IG_USER_AGENT",
                       "VID_DOWN_DATA_DIR", "VID_DOWN_OVERFLOW_DIR",
                       "TELEGRAM_API_ID", "TELEGRAM_API_HASH"})   # 🚀 big files (from my.telegram.org)


BIG_MAX_BYTES = 1_500_000_000   # big files: the most Pochi sends (Telegram allows 2000 MB)


def big_settings(s: "Settings") -> "Settings":
    """The same settings with big files on: send and receive up to 1.5 GB."""
    return dataclasses.replace(s, big_files=True, max_upload_bytes=BIG_MAX_BYTES,
                               max_download_bytes=BIG_MAX_BYTES,
                               max_fetch_bytes=max(s.max_fetch_bytes, int(BIG_MAX_BYTES * 1.1)))


def env_key(name: str) -> str:
    return _UNPREFIXED.get(name, "VID_DOWN_" + name.upper())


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


MANAGED_PREFIX = "VID_DOWN_TIMEOUT_"   # time limits: Pochi manages these herself, the config file can't override them


def load_settings(env: Mapping[str, str]) -> Settings:
    missing = [env_key(n) for n in _REQUIRED if not env.get(env_key(n), "").strip()]
    if missing:
        raise ConfigError("Missing required settings: " + ", ".join(missing))
    kwargs = {}
    for f in dataclasses.fields(Settings):
        key = env_key(f.name)
        if key.startswith(MANAGED_PREFIX):
            continue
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
