"""Netscape cookies.txt validation, safe install with backups, and expiry checks."""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Literal, Mapping

COOKIE_SITES = ("instagram", "x", "reddit")
# Cookies that prove the export was made while logged in (any one of them is enough).
SESSION_COOKIE = {"instagram": ("sessionid",), "x": ("auth_token",), "reddit": ("reddit_session", "token_v2")}


class CookieFileError(Exception):
    def __init__(self, message: str):
        super().__init__(message)
        self.message = message


@dataclass
class CookieFileInfo:
    site: Literal["instagram", "x", "reddit"]
    session_expires: float | None


def _lines(data: bytes) -> list[list[str]]:
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        raise CookieFileError("That doesn't look like a cookies.txt file.") from None
    rows = []
    for line in text.splitlines():
        if line.startswith("#HttpOnly_"):
            line = line[len("#HttpOnly_"):]
        elif line.startswith("#") or not line.strip():
            continue
        parts = line.split("\t")
        if len(parts) == 7:
            rows.append(parts)
    if not rows:
        raise CookieFileError("That doesn't look like a cookies.txt file.")
    return rows


def _site_of(domain: str) -> str | None:
    d = domain.lstrip(".").lower()
    if d == "instagram.com" or d.endswith(".instagram.com"):
        return "instagram"
    for root in ("x.com", "twitter.com"):
        if d == root or d.endswith("." + root):
            return "x"
    if d == "reddit.com" or d.endswith(".reddit.com"):
        return "reddit"
    return None


def parse_cookie_file(data: bytes) -> CookieFileInfo:
    rows = _lines(data)
    sites = {s for s in (_site_of(r[0]) for r in rows) if s}
    if len(sites) != 1:
        raise CookieFileError("I couldn't tell which site these cookies are for.")
    site = sites.pop()
    names = SESSION_COOKIE[site]
    match = [r for r in rows if _site_of(r[0]) == site and r[5] in names]
    if not match:
        raise CookieFileError(f"That file has no {names[0]} cookie — export it while logged in.")
    try:
        exp = float(match[0][4])
    except ValueError:
        exp = 0.0
    return CookieFileInfo(site, exp or None)  # type: ignore[arg-type]


def install_cookie_file(data: bytes, info: CookieFileInfo, secrets_dir: Path) -> Path:
    secrets_dir = Path(secrets_dir)
    secrets_dir.mkdir(parents=True, exist_ok=True)
    os.chmod(secrets_dir, 0o700)
    target = secrets_dir / f"{info.site}.cookies.txt"
    if target.exists():
        for i in (2, 1):
            src = target.with_name(f"{target.name}.bak{i}")
            if src.exists():
                os.replace(src, target.with_name(f"{target.name}.bak{i + 1}"))
        os.replace(target, target.with_name(f"{target.name}.bak1"))
    tmp = target.with_name(target.name + ".tmp")
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "wb") as f:
        f.write(data)
    os.chmod(tmp, 0o600)
    os.replace(tmp, target)
    return target


def expiring_soon(paths: Mapping[str, Path], now: float, within_s: float) -> list[tuple[str, float]]:
    out = []
    for site, path in paths.items():
        try:
            info = parse_cookie_file(Path(path).read_bytes())
        except (OSError, CookieFileError):
            continue
        if info.session_expires is not None and info.session_expires - now <= within_s:
            out.append((site, info.session_expires))
    return out


def session_cookie_values(path: Path) -> list[str]:
    """Every cookie value in a cookies.txt, for log redaction. Missing/bad files give []."""
    try:
        return [r[6] for r in _lines(Path(path).read_bytes()) if r[6]]
    except (OSError, CookieFileError):
        return []
