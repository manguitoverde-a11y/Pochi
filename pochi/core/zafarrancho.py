"""🃏 /zafarrancho: Pochi asks the boss's card game, running on the same Pi, for an empty table.

The game lives in its own (private) repo; Pochi only knows how to ask it for a table:
POST http://127.0.0.1:<port>/api/mesa {"clave": ...} -> {"codigo": "TUCAN-4821"}.
The key is read from the game's own folder, never typed or logged. Whoever opens the link first owns the table.
"""
from __future__ import annotations

import asyncio
import json
import re
import urllib.error
import urllib.request
from dataclasses import dataclass
from pathlib import Path

FOLDER = Path.home() / "zafarrancho"
UNIT = Path("/etc/systemd/system/zafarrancho.service")
ADDRESS_KV = "zafarrancho_address"
DEFAULT_PORT = 8420


class GameTrouble(Exception):
    """Something the boss can fix: the message says what to do."""


@dataclass
class Table:
    code: str
    link: str


def _port(unit: Path) -> int:
    try:
        found = re.search(r"^Environment=PUERTO=(\d+)", unit.read_text(), re.M)
    except OSError:
        found = None
    return int(found.group(1)) if found else DEFAULT_PORT


async def public_address(runner) -> str | None:
    """The Pi's Tailscale name (what `tailscale funnel` serves), e.g. https://casita.tail0000.ts.net"""
    try:
        res = await runner.run(["tailscale", "status", "--json"], timeout=10, stage="zafarrancho")
        name = json.loads(res.stdout or "{}").get("Self", {}).get("DNSName", "").rstrip(".")
    except Exception:
        return None
    return f"https://{name}" if res.returncode == 0 and name else None


async def post_json(url: str, body: dict) -> tuple[int, dict]:
    def go():
        req = urllib.request.Request(url, data=json.dumps(body).encode(), method="POST",
                                     headers={"content-type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=10) as r:
                return r.status, json.loads(r.read() or b"{}")
        except urllib.error.HTTPError as e:
            return e.code, {}
    return await asyncio.to_thread(go)


async def new_table(*, runner, folder: Path = FOLDER, unit: Path = UNIT, post=post_json,
                    address: str | None = None) -> Table:
    try:
        key = (folder / "datos" / "clave.txt").read_text().strip()
    except OSError:
        raise GameTrouble("🃏 Zafarrancho isn't installed on this Pi (no ~/zafarrancho). "
                          "Install it first with its instalar.sh.") from None
    try:
        status, answer = await post(f"http://127.0.0.1:{_port(unit)}/api/mesa", {"clave": key})
    except (OSError, asyncio.TimeoutError):
        raise GameTrouble("🃏 The game isn't running. On the Pi: sudo systemctl restart zafarrancho") from None
    if status == 404:
        raise GameTrouble("🃏 The game can't make tables for me yet: update the game "
                          "(bash ~/zafarrancho/actualizar.sh).")
    if status == 403:
        raise GameTrouble("🃏 The game didn't accept the code for creating tables (datos/clave.txt).")
    if status != 200 or not re.fullmatch(r"[A-Z]+-\d{4}", str(answer.get("codigo", ""))):
        raise GameTrouble("🃏 The game said no" + (f": {answer['error']}" if answer.get("error") else "") +
                          ". Try again in a minute.")
    base = (address or await public_address(runner) or "").rstrip("/")
    if not base:
        raise GameTrouble("🃏 I made table " + answer["codigo"] + ", but I can't find the Pi's ts.net address. "
                          "Send it once like this: /zafarrancho https://your-pi.your-tailnet.ts.net")
    return Table(answer["codigo"], f"{base}/?mesa={answer['codigo']}")
