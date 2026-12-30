"""🃏 /zafarrancho: Pochi asks the boss's card game (on the same Pi) for an empty table and sends him the link."""
import json

import pytest

from pochi.core import zafarrancho as Z
from pochi.engines.runner import RunResult

pytestmark = pytest.mark.anyio

STATUS = json.dumps({"Self": {"DNSName": "casita.tail0000.ts.net."}})


class Runner:
    def __init__(self, result):
        self.result, self.calls = result, []

    async def run(self, argv, *, timeout, stage, cwd=None, on_output=None):
        self.calls.append(argv)
        return self.result


def game(tmp_path, key="abc123", port=None):
    (tmp_path / "datos").mkdir()
    (tmp_path / "datos" / "clave.txt").write_text(key + "\n")
    unit = tmp_path / "zafarrancho.service"
    unit.write_text("[Service]\n" + (f"Environment=PUERTO={port}\n" if port else ""))
    return tmp_path, unit


async def test_the_public_address_comes_from_tailscale():
    assert await Z.public_address(Runner(RunResult(0, STATUS, ""))) == "https://casita.tail0000.ts.net"
    assert await Z.public_address(Runner(RunResult(1, "", "not running"))) is None


async def test_a_new_table_and_its_link(tmp_path):
    folder, unit = game(tmp_path)
    asked = []

    async def post(url, body):
        asked.append((url, body))
        return 200, {"codigo": "TUCAN-4821"}

    t = await Z.new_table(folder=folder, unit=unit, post=post, runner=Runner(RunResult(0, STATUS, "")))
    assert t.code == "TUCAN-4821" and t.link == "https://casita.tail0000.ts.net/?mesa=TUCAN-4821"
    assert asked == [("http://127.0.0.1:8420/api/mesa", {"clave": "abc123"})]   # on the Pi itself, never online


async def test_the_game_port_follows_its_service(tmp_path):
    folder, unit = game(tmp_path, port=80)
    seen = []

    async def post(url, body):
        seen.append(url)
        return 200, {"codigo": "RANA-1000"}

    await Z.new_table(folder=folder, unit=unit, post=post, runner=Runner(RunResult(0, STATUS, "")))
    assert seen == ["http://127.0.0.1:80/api/mesa"]


async def test_a_saved_address_wins_over_tailscale(tmp_path):
    folder, unit = game(tmp_path)

    async def post(url, body):
        return 200, {"codigo": "RANA-1000"}

    t = await Z.new_table(folder=folder, unit=unit, post=post, runner=Runner(RunResult(1, "", "")),
                          address="https://juego.example.com/")
    assert t.link == "https://juego.example.com/?mesa=RANA-1000"


@pytest.mark.parametrize("trouble, says", [
    ("no game", "isn't installed"),
    ("off", "isn't running"),
    ("old game", "update the game"),
    ("bad key", "code for creating tables"),
])
async def test_trouble_says_what_to_do(tmp_path, trouble, says):
    folder, unit = game(tmp_path)
    if trouble == "no game":
        (folder / "datos" / "clave.txt").unlink()

    async def post(url, body):
        if trouble == "off":
            raise ConnectionRefusedError
        return {"old game": 404, "bad key": 403}.get(trouble, 200), {}

    with pytest.raises(Z.GameTrouble, match=says):
        await Z.new_table(folder=folder, unit=unit, post=post, runner=Runner(RunResult(0, STATUS, "")))


async def test_without_a_public_address_she_says_how_to_add_one(tmp_path):
    folder, unit = game(tmp_path)

    async def post(url, body):
        return 200, {"codigo": "RANA-1000"}

    with pytest.raises(Z.GameTrouble, match="/zafarrancho https://"):
        await Z.new_table(folder=folder, unit=unit, post=post, runner=Runner(RunResult(1, "", "")))
