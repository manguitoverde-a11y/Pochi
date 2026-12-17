"""💬 Finding subtitles on OpenSubtitles: by the video's fingerprint first (exact release), then by name."""
import json
import stat

import pytest

from pochi import opensubs as O

pytestmark = pytest.mark.anyio
API = "https://api.opensubtitles.com/api/v1"


class Http:
    def __init__(self, *answers):
        self.answers, self.calls = list(answers), []

    def __call__(self, method, url, params=None, body=None, headers=None, timeout=30):
        self.calls.append((method, url, dict(params or {}), body, dict(headers or {})))
        return self.answers.pop(0)


def test_the_fingerprint_is_opensubtitles_own_hash(tmp_path):
    f = tmp_path / "zeros.bin"
    f.write_bytes(b"\0" * 131072)
    assert O.movie_hash(f) == "0000000000020000"                     # size + sums of the ends (all zero here)
    g = tmp_path / "ones.bin"
    g.write_bytes(b"\x01" + b"\0" * 131071)
    assert O.movie_hash(g) == "0000000000020001"
    tiny = tmp_path / "tiny.bin"
    tiny.write_bytes(b"x")
    assert O.movie_hash(tiny) is None                                 # too small to fingerprint


def test_languages_are_en_es_pt():
    assert O.LANGS == ("en", "es", "pt")
    assert O.API_LANG == {"en": "en", "es": "es", "pt": "pt-br,pt-pt"}


async def test_connecting_with_an_api_key_keeps_it_privately(tmp_path):
    http = Http({"data": []})
    s = O.OpenSubs(tmp_path / "os.json", http=http)
    await s.connect("KEY1")
    method, url, _, _, headers = http.calls[0]
    assert headers["Api-Key"] == "KEY1" and headers["User-Agent"].startswith("Pochi v")
    assert json.loads((tmp_path / "os.json").read_text())["api_key"] == "KEY1"
    assert stat.S_IMODE((tmp_path / "os.json").stat().st_mode) == 0o600


async def test_a_bad_key_is_refused(tmp_path):
    s = O.OpenSubs(tmp_path / "os.json", http=Http({"status_code": 401, "message": "Invalid API key"}))
    with pytest.raises(O.SubsError, match="key"):
        await s.connect("BAD")
    assert not s.connected()


async def test_the_best_match_wins_fingerprint_first(tmp_path):
    (tmp_path / "os.json").write_text(json.dumps({"api_key": "K"}))
    found = {"data": [
        {"attributes": {"download_count": 9000, "moviehash_match": False, "language": "es",
                        "files": [{"file_id": 1, "file_name": "popular.srt"}]}},
        {"attributes": {"download_count": 10, "moviehash_match": True, "language": "es",
                        "files": [{"file_id": 2, "file_name": "exact.srt"}]}}]}
    http = Http(found)
    s = O.OpenSubs(tmp_path / "os.json", http=http)
    best = await s.search("abc123", "John Wick (2014) [720p]", "es")
    assert best == {"file_id": 2, "file_name": "exact.srt", "exact": True}
    params = http.calls[0][2]
    assert params == {"moviehash": "abc123", "query": "john wick (2014) [720p]", "languages": "es"}


async def test_nothing_found_is_none(tmp_path):
    (tmp_path / "os.json").write_text(json.dumps({"api_key": "K"}))
    s = O.OpenSubs(tmp_path / "os.json", http=Http({"data": []}))
    assert await s.search("h", "x", "pt") is None


async def test_download_gives_the_text_and_whats_left_today(tmp_path):
    (tmp_path / "os.json").write_text(json.dumps({"api_key": "K"}))
    http = Http({"link": "https://dl.opensubtitles.com/x.srt", "remaining": 4})
    s = O.OpenSubs(tmp_path / "os.json", http=http, fetch=lambda url: "1\n00:00:01,000 --> 00:00:02,000\nHola\n")
    text, left = await s.download(2)
    assert "Hola" in text and left == 4
    assert http.calls[0][:2] == ("POST", API + "/download") and http.calls[0][3] == {"file_id": 2}


async def test_the_daily_limit_is_said_plainly(tmp_path):
    (tmp_path / "os.json").write_text(json.dumps({"api_key": "K"}))
    http = Http({"status_code": 406, "message": "You have downloaded your allowed 5 subtitles for 24h",
                 "reset_time": "13 hours"})
    s = O.OpenSubs(tmp_path / "os.json", http=http)
    with pytest.raises(O.SubsError, match="limit"):
        await s.download(2)


async def test_signing_in_raises_the_limit_and_renews_itself(tmp_path):
    (tmp_path / "os.json").write_text(json.dumps({"api_key": "K"}))
    clock = [1000.0]
    http = Http({"token": "JWT1", "user": {"allowed_downloads": 20}},
                {"link": "https://dl/x", "remaining": 19},
                {"token": "JWT2", "user": {"allowed_downloads": 20}},
                {"link": "https://dl/y", "remaining": 18})
    s = O.OpenSubs(tmp_path / "os.json", http=http, fetch=lambda url: "x", clock=lambda: clock[0])
    assert await s.login("me", "pw") == 20
    await s.download(1)
    assert http.calls[1][4]["Authorization"] == "Bearer JWT1"
    clock[0] += 24 * 3600                                             # the sign-in lasts a day
    await s.download(1)
    assert http.calls[2][3] == {"username": "me", "password": "pw"} and http.calls[3][4]["Authorization"] == "Bearer JWT2"
    saved = json.loads((tmp_path / "os.json").read_text())
    assert saved["username"] == "me"
