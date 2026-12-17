"""🧲 Torrents through Seedr: the torrent runs on Seedr's servers, so the home IP is never in the swarm."""
import json
import logging
import stat

import pytest

from pochi import seedr as S

pytestmark = pytest.mark.anyio

MAGNET = ("magnet:?xt=urn:btih:" + "a" * 40 + "&dn=Big.Buck.Bunny.2008.1080p&tr=udp%3A%2F%2Ftracker.example%3A80")


# --- magnets ---------------------------------------------------------------------------------------

def test_magnets_are_found_in_a_message():
    assert S.find_magnets(f"look {MAGNET} nice") == [MAGNET]
    assert S.find_magnets("magnet:?xt=urn:btih:short") == []
    assert S.find_magnets("https://example.com") == []
    assert S.find_magnets(f"{MAGNET}\n{MAGNET}") == [MAGNET]                   # once each


def test_a_magnet_has_a_readable_name():
    assert S.magnet_name(MAGNET) == "Big.Buck.Bunny.2008.1080p"
    assert S.magnet_name("magnet:?xt=urn:btih:" + "b" * 40) == "torrent"
    assert S.magnet_hash(MAGNET) == "a" * 40


# --- which files to send ---------------------------------------------------------------------------

def f(name, size, fid=1):
    return {"name": name, "size": size, "folder_file_id": fid}


def test_videos_are_picked_and_extras_skipped():
    files = [f("movie.mkv", 900_000_000, 1), f("movie.srt", 50_000, 2), f("info.nfo", 1_000, 3),
             f("sample.mkv", 20_000_000, 4)]
    picked = S.pick_files(files, cap=1_500_000_000)
    assert [p["name"] for p in picked] == ["movie.mkv"]                         # no "sample" clips


def test_a_season_comes_in_order_up_to_ten():
    files = [f(f"Show.S01E{i:02d}.mp4", 300_000_000, i) for i in range(12, 0, -1)]
    picked = S.pick_files(files, cap=1_500_000_000)
    assert [p["name"] for p in picked] == [f"Show.S01E{i:02d}.mp4" for i in range(1, 11)]


def test_no_videos_means_music_or_the_biggest_file():
    assert [p["name"] for p in S.pick_files([f("a.mp3", 5), f("b.flac", 9), f("c.txt", 1)], cap=100)] \
        == ["a.mp3", "b.flac"]
    assert [p["name"] for p in S.pick_files([f("book.pdf", 50), f("x.txt", 1)], cap=100)] == ["book.pdf"]


def test_files_too_big_for_telegram_are_left_out():
    assert S.pick_files([f("huge.mkv", 3_000_000_000)], cap=1_500_000_000) == []


# --- the account: connected once with a code, no password kept ---------------------------------------

class Http:
    def __init__(self, *answers):
        self.answers, self.calls = list(answers), []

    def __call__(self, method, url, params=None, data=None, timeout=30):
        self.calls.append((method, url, dict(params or {}), dict(data or {})))
        return self.answers.pop(0)


async def test_connecting_with_a_code_saves_only_a_token(tmp_path):
    http = Http({"device_code": "DEV", "user_code": "AB12CD", "verification_url": "https://www.seedr.cc/devices",
                 "expires_in": 600, "interval": 5},
                {"error": "authorization_pending"},
                {"access_token": "TOKEN1"})
    s = S.Seedr(tmp_path / "seedr.json", http=http)
    assert not s.connected()
    code = await s.start_connect()
    assert code["user_code"] == "AB12CD" and http.calls[0][2]["client_id"] == "seedr_xbmc"
    assert await s.finish_connect("DEV") is False                              # not typed in yet
    assert await s.finish_connect("DEV") is True
    assert s.connected()
    saved = json.loads((tmp_path / "seedr.json").read_text())
    assert saved == {"access_token": "TOKEN1", "device_code": "DEV"}
    assert stat.S_IMODE((tmp_path / "seedr.json").stat().st_mode) == 0o600
    s.disconnect()
    assert not s.connected()


async def test_an_expired_token_is_renewed_once_by_itself(tmp_path):
    (tmp_path / "seedr.json").write_text(json.dumps({"access_token": "OLD", "device_code": "DEV"}))
    http = Http({"error": "expired_token", "status_code": 401}, {"access_token": "NEW"},
                {"space_used": 10, "space_max": 2_000_000_000})
    s = S.Seedr(tmp_path / "seedr.json", http=http)
    assert await s.space() == (10, 2_000_000_000)
    assert http.calls[2][2]["access_token"] == "NEW" and http.calls[2][2]["func"] == "get_memory_bandwidth"
    assert json.loads((tmp_path / "seedr.json").read_text())["access_token"] == "NEW"


async def test_the_api_calls(tmp_path):
    (tmp_path / "seedr.json").write_text(json.dumps({"access_token": "T", "device_code": "D"}))
    http = Http({"result": True, "title": "Bunny", "torrent_hash": "a" * 40},
                {"folders": [], "files": [], "torrents": []},
                {"url": "https://dl.seedr.cc/x"}, {"result": True})
    s = S.Seedr(tmp_path / "seedr.json", http=http)
    assert (await s.add_magnet(MAGNET))["title"] == "Bunny"
    await s.contents(7)
    assert await s.file_url(55) == "https://dl.seedr.cc/x"
    await s.delete("folder", 7)
    funcs = [(c[2]["func"], c[3]) for c in http.calls]
    assert funcs == [("add_torrent", {"torrent_magnet": MAGNET, "folder_id": "-1"}),
                     ("list_contents", {"content_type": "folder", "content_id": "7"}),
                     ("fetch_file", {"folder_file_id": "55"}),
                     ("delete", {"delete_arr": '[{"type":"folder","id":7}]'})]


async def test_not_connected_says_so(tmp_path):
    with pytest.raises(S.NotConnected):
        await S.Seedr(tmp_path / "seedr.json", http=Http()).space()


def test_refusals_in_plain_words():
    assert "space" in S.refusal({"result": "not_enough_space_added_to_wishlist"})
    assert "queue" in S.refusal({"result": "queue_full_added_to_wishlist"})
    assert S.refusal({"result": "something_new"}) == "Seedr said: something new"


async def test_an_unexpected_answer_keeps_waiting_and_logs_only_its_field_names(tmp_path, caplog):
    http = Http({"status": "waiting", "secret_thing": "VALUE123"}, {"token": "TOKEN2"})
    s = S.Seedr(tmp_path / "seedr.json", http=http)
    with caplog.at_level(logging.INFO, logger="pochi.seedr"):
        assert await s.finish_connect("DEV") is False
    assert "secret_thing, status" in caplog.text and "VALUE123" not in caplog.text
    assert await s.finish_connect("DEV") is True and s.token() == "TOKEN2"   # another name for the token


async def test_a_refused_code_stops_waiting(tmp_path):
    for err in ("access_denied", "expired_token", "invalid_grant"):
        with pytest.raises(S.SeedrError):
            await S.Seedr(tmp_path / "seedr.json", http=Http({"error": err})).finish_connect("DEV")


async def test_an_empty_token_is_still_waiting_said_once_with_empty_fields_marked(tmp_path, caplog):
    pending = {"access_token": None, "expires_in": 600, "token_type": "Bearer"}
    http = Http(dict(pending), dict(pending), {"access_token": "REAL", "expires_in": 600, "token_type": "Bearer"})
    s = S.Seedr(tmp_path / "seedr.json", http=http)
    with caplog.at_level(logging.INFO, logger="pochi.seedr"):
        assert await s.finish_connect("DEV") is False
        assert await s.finish_connect("DEV") is False
        assert await s.finish_connect("DEV") is True
    said = [m for m in caplog.messages if "unexpected" in m]
    assert said == ["Seedr: unexpected answer while connecting (fields: access_token (empty), expires_in, "
                    "token_type), still waiting"]                               # once, not every 5 seconds
    assert s.token() == "REAL"


# --- sign in with email + password, once (the password is never kept) -----------------------------------

async def test_login_keeps_tokens_never_the_password(tmp_path):
    http = Http({"access_token": "ACC", "refresh_token": "REF", "expires_in": 3600, "token_type": "Bearer"})
    s = S.Seedr(tmp_path / "seedr.json", http=http)
    await s.login("me@example.com", "hunter2")
    method, url, params, data = http.calls[0]
    assert method == "POST" and url == "https://www.seedr.cc/oauth_test/token.php"
    assert data == {"grant_type": "password", "client_id": "seedr_chrome", "type": "login",
                    "username": "me@example.com", "password": "hunter2"}
    saved = (tmp_path / "seedr.json").read_text()
    assert json.loads(saved) == {"access_token": "ACC", "refresh_token": "REF"}
    assert "hunter2" not in saved and "me@example.com" not in saved
    assert stat.S_IMODE((tmp_path / "seedr.json").stat().st_mode) == 0o600


async def test_a_wrong_password_is_said_plainly(tmp_path):
    http = Http({"error": "invalid_grant", "error_description": "Invalid username and password combination"})
    s = S.Seedr(tmp_path / "seedr.json", http=http)
    with pytest.raises(S.SeedrError, match="email or password"):
        await s.login("me@example.com", "nope")
    assert not s.connected()


async def test_an_expired_login_renews_with_its_refresh_token(tmp_path):
    (tmp_path / "seedr.json").write_text(json.dumps({"access_token": "OLD", "refresh_token": "REF"}))
    http = Http({"error": "expired_token", "status_code": 401}, {"access_token": "NEW", "expires_in": 3600},
                {"space_used": 1, "space_max": 2})
    s = S.Seedr(tmp_path / "seedr.json", http=http)
    assert await s.space() == (1, 2)
    assert http.calls[1][3] == {"grant_type": "refresh_token", "refresh_token": "REF", "client_id": "seedr_chrome"}
    assert json.loads((tmp_path / "seedr.json").read_text()) == {"access_token": "NEW", "refresh_token": "REF"}


def test_login_words_are_read_from_one_message():
    assert S.parse_login("/seedr login me@example.com my pass word") == ("me@example.com", "my pass word")
    assert S.parse_login("/seedr@somebot login me@example.com pw") == ("me@example.com", "pw")
    assert S.parse_login("/seedr login") is None and S.parse_login("/seedr") is None
    assert S.parse_login("/seedr login notanemail pw") is None
