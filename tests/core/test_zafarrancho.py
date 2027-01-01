"""🃏 /zafarrancho: Pochi asks the boss's card game (on the same Pi) for an empty table and sends him the link."""
import asyncio
import json

import pytest

from pochi.core import zafarrancho as Z
from pochi.core.errors import TimedOut
from pochi.engines.runner import RunResult
from pochi.text import messages as M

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
    ("no game", lambda: M.ZAF_NOT_INSTALLED),
    ("off", lambda: M.ZAF_NOT_RUNNING.format(command=Z.RESTART)),
    ("old game", lambda: M.ZAF_OLD_GAME),
    ("bad key", lambda: M.ZAF_BAD_KEY),
])
async def test_trouble_says_what_to_do(tmp_path, trouble, says):
    folder, unit = game(tmp_path)
    if trouble == "no game":
        (folder / "datos" / "clave.txt").unlink()

    async def post(url, body):
        if trouble == "off":
            raise ConnectionRefusedError
        return {"old game": 404, "bad key": 403}.get(trouble, 200), {}

    with pytest.raises(Z.GameTrouble) as e:
        await Z.new_table(folder=folder, unit=unit, post=post, runner=Runner(RunResult(0, STATUS, "")))
    assert str(e.value) == says()   # 💬 in her voice and language, like everything she says


async def test_without_a_public_address_she_says_how_to_add_one(tmp_path):
    folder, unit = game(tmp_path)

    async def post(url, body):
        return 200, {"codigo": "RANA-1000"}

    with pytest.raises(Z.GameTrouble) as e:
        await Z.new_table(folder=folder, unit=unit, post=post, runner=Runner(RunResult(1, "", "")))
    assert str(e.value) == M.ZAF_NO_ADDRESS.format(code="RANA-1000") and "/zafarrancho https://" in str(e.value)


async def test_the_game_saying_no_passes_on_its_reason(tmp_path):
    folder, unit = game(tmp_path)

    async def post(url, body):
        return 503, {"error": "Hay demasiadas mesas abiertas."}

    with pytest.raises(Z.GameTrouble) as e:
        await Z.new_table(folder=folder, unit=unit, post=post, runner=Runner(RunResult(0, STATUS, "")))
    assert "Hay demasiadas mesas abiertas." in str(e.value)


# ---- /zafarrancho update: the game's own actualizar.sh does the work and answers with one line of JSON ------

class Script:
    """The game's updater: remembers how it was called, answers with these results in turn."""
    def __init__(self, *results):
        self.results, self.calls = list(results), []

    async def run(self, argv, *, timeout, stage, cwd=None, on_output=None):
        self.calls.append(argv)
        r = self.results.pop(0)
        if isinstance(r, Exception):
            raise r
        return r


def says(code=0, noise="", **answer):
    return RunResult(code, noise + json.dumps(answer, ensure_ascii=False) + "\n", "")


def updatable(tmp_path):
    (tmp_path / "actualizar.sh").write_text('#!/usr/bin/env bash\n[ "$1" = --bot ] && echo hi\n')
    return tmp_path


async def test_update_tells_what_changed(tmp_path):
    folder = updatable(tmp_path)
    s = Script(says(noise="bajando...\n", estado="listo", cambios=["Dados {nuevos}", "Sonidos"]))
    reply = await Z.update(s, folder=folder)
    assert s.calls == [["bash", str(folder / "actualizar.sh"), "--bot"]]   # never --si on its own
    assert "• Dados {nuevos}\n• Sonidos" in reply.text and not reply.ask


async def test_a_long_list_of_changes_is_cut(tmp_path):
    reply = await Z.update(Script(says(estado="listo", cambios=[f"cambio {i}" for i in range(14)])),
                           folder=updatable(tmp_path))
    assert "cambio 9" in reply.text and "cambio 10" not in reply.text and "+4" in reply.text


async def test_nothing_new(tmp_path):
    reply = await Z.update(Script(says(estado="igual")), folder=updatable(tmp_path))
    assert reply.text == M.ZAF_SAME and not reply.ask


async def test_a_game_that_would_be_lost_is_asked_about_first(tmp_path):
    folder = updatable(tmp_path)
    s = Script(says(estado="partida", partidas=2), says(estado="listo", cambios=["Reglas"]))
    first = await Z.update(s, folder=folder)
    assert first.ask and "2" in first.text
    second = await Z.update(s, confirmed=True, folder=folder)
    assert s.calls[1][-2:] == ["--bot", "--si"] and not second.ask


async def test_by_hand_and_failed_say_why(tmp_path):
    folder = updatable(tmp_path)
    hand = await Z.update(Script(says(estado="mano", mensaje="El juego está apagado.")), folder=folder)
    assert "El juego está apagado." in hand.text and "actualizar.sh" in hand.text
    failed = await Z.update(Script(says(1, estado="falla", mensaje="No hay internet.")), folder=folder)
    assert "No hay internet." in failed.text


@pytest.mark.parametrize("result", [
    RunResult(1, "", "bash: oops /home/secret"), RunResult(0, "hola\n", ""), RunResult(0, "[1]\n", ""),
    says(estado="otra cosa"), says(1, estado="listo"), TimedOut("zafarrancho", minutes=5)])
async def test_an_answer_she_cant_read_is_never_called_a_success(tmp_path, result):
    reply = await Z.update(Script(result), folder=updatable(tmp_path))
    assert reply.text == M.ZAF_UNSURE.format(command=Z.BY_HAND) and not reply.ask


async def test_an_old_updater_is_never_run(tmp_path):
    """The old actualizar.sh ignores --bot and would end up asking for a password."""
    (tmp_path / "actualizar.sh").write_text("git merge\n")
    s = Script()
    reply = await Z.update(s, folder=tmp_path)
    assert s.calls == [] and reply.text == M.ZAF_FIRST_BY_HAND.format(command=Z.BY_HAND)


async def test_no_game_on_this_pi(tmp_path):
    with pytest.raises(Z.GameTrouble) as e:
        await Z.update(Script(), folder=tmp_path)
    assert str(e.value) == M.ZAF_NOT_INSTALLED


async def test_two_updates_never_run_at_once(tmp_path):
    folder, go = updatable(tmp_path), asyncio.Event()

    class Slow(Script):
        async def run(self, *a, **k):
            await go.wait()
            return await super().run(*a, **k)

    s = Slow(says(estado="igual"), says(estado="igual"))
    first = asyncio.create_task(Z.update(s, folder=folder))
    await asyncio.sleep(0)
    assert (await Z.update(s, folder=folder)).text == M.ZAF_BUSY
    go.set()
    await first
    assert len(s.calls) == 1
    assert (await Z.update(s, folder=folder)).text == M.ZAF_SAME   # free again


def test_an_old_yes_doesnt_count():
    """The button said yes to losing THAT game: hours later there may be another one, so she checks again."""
    assert Z.still_valid(asked=1000, now=1000 + 9 * 60)
    assert not Z.still_valid(asked=1000, now=1000 + 11 * 60)


# ---- /zafarrancho partidas: the games people played, as one file for the boss ------------------------------

async def test_the_saved_games_come_as_one_file(tmp_path):
    folder, unit = game(tmp_path, port=80)
    asked = []

    async def post(url, body):
        asked.append((url, body))
        return 200, b"\x1f\x8bgames", "3"

    games = await Z.saved_games(folder=folder, unit=unit, post=post)
    assert games.data == b"\x1f\x8bgames" and games.count == 3
    assert asked == [("http://127.0.0.1:80/api/estudio", {"clave": "abc123"})]   # on the Pi itself


@pytest.mark.parametrize("status, says", [
    (204, lambda: M.ZAF_NO_GAMES),
    (404, lambda: M.ZAF_OLD_FOR_GAMES),
    (403, lambda: M.ZAF_BAD_KEY),
    (500, lambda: M.ZAF_SAID_NO.format(why="").replace(" .", ".")),
    (200, lambda: M.ZAF_GAMES_TOO_BIG),
    (None, lambda: M.ZAF_NOT_RUNNING.format(command=Z.RESTART)),
])
async def test_no_saved_games_says_why(tmp_path, monkeypatch, status, says):
    folder, unit = game(tmp_path)
    monkeypatch.setattr(Z, "TELEGRAM_MAX", 4)

    async def post(url, body):
        if status is None:
            raise ConnectionRefusedError
        return status, b"12345", "1"

    with pytest.raises(Z.GameTrouble) as e:
        await Z.saved_games(folder=folder, unit=unit, post=post)
    assert str(e.value) == says()


async def test_the_real_request_reads_the_file_and_its_count():
    import http.server
    import threading

    class Game(http.server.BaseHTTPRequestHandler):
        def do_POST(self):
            ok = json.loads(self.rfile.read(int(self.headers["content-length"]))) == {"clave": "abc123"}
            self.send_response(200 if ok else 403)
            self.send_header("x-partidas", "2")
            self.end_headers()
            self.wfile.write(b"\x1f\x8b")

        def log_message(self, *a):
            pass

    server = http.server.HTTPServer(("127.0.0.1", 0), Game)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        url = f"http://127.0.0.1:{server.server_port}/api/estudio"
        assert await Z.post_file(url, {"clave": "abc123"}) == (200, b"\x1f\x8b", "2")
        assert (await Z.post_file(url, {"clave": "no"}))[0] == 403
    finally:
        server.shutdown()
        server.server_close()
