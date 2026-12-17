"""🏴‍☠️ Torrents through Seedr: the torrent runs on Seedr's servers, so the home IP is never in the swarm."""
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


# --- the account: a personal access token from Seedr's site (no password ever) ----------------------------

class Http:
    def __init__(self, *answers):
        self.answers, self.calls = list(answers), []

    def __call__(self, method, url, params=None, data=None, timeout=30, headers=None):
        self.calls.append((method, url, dict(params or {}), dict(data or {}), dict(headers or {})))
        return self.answers.pop(0)


API = "https://v2.seedr.cc/api/v0.1/p"


async def test_connecting_checks_the_token_then_keeps_it_privately(tmp_path):
    http = Http({"account": {"storage": {"used": 5, "limit": 2_000_000_000}}})
    s = S.Seedr(tmp_path / "seedr.json", http=http)
    assert not s.connected()
    await s.connect("PAT123")
    method, url, _, _, headers = http.calls[0]
    assert (method, url) == ("GET", API + "/user") and headers["Authorization"] == "Bearer PAT123"
    assert json.loads((tmp_path / "seedr.json").read_text()) == {"access_token": "PAT123"}
    assert stat.S_IMODE((tmp_path / "seedr.json").stat().st_mode) == 0o600
    s.disconnect()
    assert not s.connected()


async def test_a_bad_token_is_refused_and_not_kept(tmp_path):
    http = Http({"error": "http 401", "status_code": 401, "reason_phrase": "Unauthorized"})
    s = S.Seedr(tmp_path / "seedr.json", http=http)
    with pytest.raises(S.SeedrError, match="token"):
        await s.connect("WRONG")
    assert not s.connected()


async def test_the_api_calls(tmp_path):
    (tmp_path / "seedr.json").write_text(json.dumps({"access_token": "T"}))
    http = Http({"user_torrent_id": 31, "title": "Bunny"},
                {"tasks": [{"id": 31, "name": "Bunny", "state": "downloading", "progress": 40}]},
                {"folders": [{"id": 8, "path": "Bunny/Extras"}], "files": [{"id": 55, "name": "a.mkv", "size": 9}]},
                {"folders": [], "files": [{"id": 56, "name": "b.mkv", "size": 3}]},
                {"url": "https://dl.seedr.cc/x", "name": "a.mkv"},
                {}, {},
                {"account": {"storage": {"used": 10, "limit": 2_000_000_000}}})
    s = S.Seedr(tmp_path / "seedr.json", http=http)
    assert (await s.add_magnet(MAGNET))["user_torrent_id"] == 31
    assert (await s.tasks())[0]["progress"] == 40
    files = await s.all_files(7)
    assert [(f["folder_file_id"], f["name"]) for f in files] == [(55, "a.mkv"), (56, "Extras/b.mkv")]
    assert await s.file_url(55) == "https://dl.seedr.cc/x"
    await s.delete("folder", 7)
    await s.delete("torrent", 31)
    assert await s.space() == (10, 2_000_000_000)
    calls = [(c[0], c[1][len(API):], c[3]) for c in http.calls]
    assert calls == [("POST", "/tasks", {"magnet": MAGNET}), ("GET", "/tasks", {}),
                     ("GET", "/fs/folder/7/contents", {}), ("GET", "/fs/folder/8/contents", {}),
                     ("GET", "/download/file/55/url", {}), ("DELETE", "/fs/folder/7", {}),
                     ("DELETE", "/tasks/31", {}), ("GET", "/user", {})]
    assert all(c[4]["Authorization"] == "Bearer T" for c in http.calls)


async def test_not_connected_says_so(tmp_path):
    with pytest.raises(S.NotConnected):
        await S.Seedr(tmp_path / "seedr.json", http=Http()).space()


async def test_a_rejected_token_later_means_not_connected(tmp_path):
    (tmp_path / "seedr.json").write_text(json.dumps({"access_token": "OLD"}))
    s = S.Seedr(tmp_path / "seedr.json", http=Http({"error": "http 401", "status_code": 401}))
    with pytest.raises(S.NotConnected):
        await s.tasks()


def test_refusals_in_plain_words():
    assert "space" in S.refusal({"reason_phrase": "not_enough_space_added_to_wishlist"})
    assert "queue" in S.refusal({"result": "queue_full_added_to_wishlist"})
    assert S.refusal({"reason_phrase": "Something New"}) == "Seedr said: Something New"
    assert S.refusal({"status_code": 500}) == "Seedr said: error 500"


def test_token_words_are_read_from_one_message():
    assert S.parse_token("/seedr token abc.DEF-123_x") == "abc.DEF-123_x"
    assert S.parse_token("/seedr@somebot token  xyz ") == "xyz"
    assert S.parse_token("/seedr token") is None and S.parse_token("/seedr") is None


async def test_the_token_only_goes_to_seedr_when_downloading(tmp_path):
    (tmp_path / "seedr.json").write_text(json.dumps({"access_token": "T"}))
    seen = []

    def fetch(url, dest, counter, timeout, headers):
        seen.append(headers)
    s = S.Seedr(tmp_path / "seedr.json", http=Http(), fetch=fetch)
    await s.download("https://dl.seedr.cc/f/1", tmp_path / "a")
    await s.download("https://cdn.example.net/f/1", tmp_path / "b")
    assert seen == [{"Authorization": "Bearer T"}, None]
