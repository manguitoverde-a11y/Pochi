"""🎮 Discord: the bot's token. A private file (only Pochi's user can read it), never in backups or logs."""
from __future__ import annotations

import json
import os
import re
from pathlib import Path

_TOKEN = re.compile(r"^/discord(?:@\w+)?\s+token\s+(\S+)\s*$", re.I)


def parse_token(text: str | None) -> str | None:
    """'/discord token abc' -> 'abc'."""
    m = _TOKEN.match((text or "").strip())
    return m.group(1) if m else None


class DiscordToken:
    def __init__(self, path: Path):
        self.path = Path(path)

    def get(self) -> str | None:
        try:
            data = json.loads(self.path.read_text())
        except (OSError, ValueError):
            return None
        token = data.get("token") if isinstance(data, dict) else None
        return token or None

    def save(self, token: str) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".tmp")
        tmp.unlink(missing_ok=True)
        fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)   # private from the first byte
        with os.fdopen(fd, "w") as f:
            json.dump({"token": token}, f)
        tmp.replace(self.path)

    def forget(self) -> None:
        self.path.unlink(missing_ok=True)
