"""🃏 /zafarrancho: Pochi asks the boss's card game, running on the same Pi, for an empty table.

The game lives in its own (private) repo; Pochi only knows how to ask it for a table:
POST http://127.0.0.1:<port>/api/mesa {"clave": ...} -> {"codigo": "TUCAN-4821"}.
The key is read from the game's own folder, never typed or logged. Whoever opens the link first owns the table.

/zafarrancho update runs the game's own updater, `actualizar.sh --bot [--si]`: no questions, no sudo. Its last line
is JSON: {"estado": "listo" (+ cambios) | "igual" | "partida" (+ partidas) | "mano" (+ mensaje) | "falla" (+ mensaje)}.
--si (a game may be lost) is only sent after the boss taps yes.
"""
from __future__ import annotations

import asyncio
import json
import logging
import re
import urllib.error
import urllib.request
from dataclasses import dataclass
from pathlib import Path

from ..text import messages as M

log = logging.getLogger(__name__)

FOLDER = Path.home() / "zafarrancho"
UNIT = Path("/etc/systemd/system/zafarrancho.service")
ADDRESS_KV = "zafarrancho_address"
DEFAULT_PORT = 8420
UPDATE_TIMEOUT = 300
YES_LASTS = 600      # seconds a "yes, update anyway" button is good for
SHOWN = 10           # changes listed after an update
BY_HAND = "bash ~/zafarrancho/actualizar.sh"
_updating = asyncio.Lock()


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


@dataclass
class Reply:
    text: str
    ask: bool = False    # a game would be lost: show the yes/no buttons


def still_valid(asked: float, now: float) -> bool:
    """A yes is about the game that was going on when she asked, not one that started hours later."""
    return now - asked <= YES_LASTS


def _read_answer(res) -> Reply:
    try:
        answer = json.loads(res.stdout.strip().splitlines()[-1])
        state = answer["estado"]
    except (IndexError, ValueError, KeyError, TypeError):
        return Reply(M.ZAF_UNSURE.format(command=BY_HAND))
    why = str(answer.get("mensaje") or "").strip()
    if state == "falla":
        return Reply(M.ZAF_FAILED.format(why=why).strip())
    if res.returncode != 0:
        return Reply(M.ZAF_UNSURE.format(command=BY_HAND))
    if state == "listo":
        changes = [str(c) for c in answer.get("cambios") or []]
        lines = [f"• {c}" for c in changes[:SHOWN]]
        if len(changes) > SHOWN:
            lines.append(f"… +{len(changes) - SHOWN}")
        return Reply(M.ZAF_UPDATED.format(changes="\n".join(lines)).strip())
    if state == "igual":
        return Reply(M.ZAF_SAME)
    if state == "partida":
        return Reply(M.ZAF_LOSES.format(n=answer.get("partidas", 1)), ask=True)
    if state == "mano":
        return Reply(M.ZAF_BY_HAND.format(why=why, command=BY_HAND))
    return Reply(M.ZAF_UNSURE.format(command=BY_HAND))


async def update(runner, *, confirmed: bool = False, folder: Path = FOLDER) -> Reply:
    """Update the game. confirmed: the boss said yes to losing the game in progress."""
    script = folder / "actualizar.sh"
    try:
        ready = "--bot" in script.read_text()
    except OSError:
        raise GameTrouble("🃏 Zafarrancho isn't installed on this Pi (no ~/zafarrancho). "
                          "Install it first with its instalar.sh.") from None
    if not ready:   # the old updater ignores --bot and would ask for a password
        return Reply(M.ZAF_FIRST_BY_HAND.format(command=BY_HAND))
    if _updating.locked():
        return Reply(M.ZAF_BUSY)
    async with _updating:
        try:
            res = await runner.run(["bash", str(script), "--bot", *(["--si"] if confirmed else [])],
                                   timeout=UPDATE_TIMEOUT, stage="zafarrancho", cwd=folder)
        except Exception as e:   # took too long, bash missing...
            log.warning("zafarrancho: the update stopped (%s)", type(e).__name__)
            return Reply(M.ZAF_UNSURE.format(command=BY_HAND))
    log.info("zafarrancho: updater finished (exit %d)", res.returncode)
    return _read_answer(res)
