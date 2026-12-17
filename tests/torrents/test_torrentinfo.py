"""🏴‍☠️ A torrent's file list, fetched by its ID from public caches (no contact with the swarm), checked
against the magnet so a wrong file can't sneak in; and a magnet that asks for only some files (so=)."""
import hashlib

import pytest

from pochi import torrentinfo as T

pytestmark = pytest.mark.anyio


def benc(x):
    if isinstance(x, int):
        return b"i%de" % x
    if isinstance(x, str):
        x = x.encode()
    if isinstance(x, bytes):
        return b"%d:%s" % (len(x), x)
    if isinstance(x, list):
        return b"l" + b"".join(benc(i) for i in x) + b"e"
    return b"d" + b"".join(benc(k) + benc(v) for k, v in sorted(x.items())) + b"e"


INFO = {"name": "Show S01", "piece length": 262144, "pieces": b"x" * 20,
        "files": [{"length": 700_000_000, "path": ["S01E01.mkv"]},
                  {"length": 700_000_000, "path": ["S01E02.mkv"]},
                  {"length": 50_000, "path": ["Subs", "S01E01.es.srt"]}]}
TORRENT = benc({"announce": "udp://t", "info": INFO})
HASH = hashlib.sha1(benc(INFO)).hexdigest()


def test_a_season_file_list_is_read_and_checked():
    files = T.parse_torrent(TORRENT, HASH)
    assert files == [{"index": 0, "path": "S01E01.mkv", "size": 700_000_000},
                     {"index": 1, "path": "S01E02.mkv", "size": 700_000_000},
                     {"index": 2, "path": "Subs/S01E01.es.srt", "size": 50_000}]
    assert T.parse_torrent(TORRENT, "0" * 40) is None                    # not the torrent we asked for


def test_a_single_file_torrent():
    info = {"name": "movie.mkv", "length": 900, "piece length": 1, "pieces": b""}
    data = benc({"info": info})
    assert T.parse_torrent(data, hashlib.sha1(benc(info)).hexdigest()) == [{"index": 0, "path": "movie.mkv", "size": 900}]


def test_junk_is_none():
    for junk in (b"", b"<html>not found</html>", b"d4:infoi3ee", b"l" * 10):
        assert T.parse_torrent(junk, HASH) is None


def test_the_id_comes_out_of_the_magnet_in_both_spellings():
    assert T.info_hash("magnet:?xt=urn:btih:" + "AB" * 20 + "&dn=x") == "ab" * 20
    b32 = "MFRGGZDFMZTWQ2LKNNWG23TPOBYXE43U"                                # base32 of abcdefghijklmnopqrst
    assert T.info_hash("magnet:?xt=urn:btih:" + b32) == b"abcdefghijklmnopqrst".hex()


def test_only_the_chosen_files_go_in_the_magnet():
    m = "magnet:?xt=urn:btih:" + "a" * 40 + "&dn=Show"
    assert T.select(m, [0, 1, 2, 5, 7, 8]) == m + "&so=0-2,5,7-8"
    assert T.select(m + "&so=9", [3]) == m + "&so=3"                        # an old selection is replaced
    assert T.select(m, []) == m


async def test_the_caches_are_tried_until_one_has_it():
    asked = []

    def get(url, timeout=10):
        asked.append(url)
        if "first" in url:
            raise OSError("down")
        if "second" in url:
            return b"<html>cloudflare</html>"
        return TORRENT
    caches = ["https://first.example/{HASH}.torrent", "https://second.example/{hash}",
              "https://third.example/t/{HASH}"]
    files = await T.file_list("magnet:?xt=urn:btih:" + HASH, get=get, caches=caches)
    assert len(files) == 3 and asked[-1] == f"https://third.example/t/{HASH.upper()}"


async def test_no_cache_has_it_is_none():
    def get(url, timeout=10):
        raise OSError("down")
    assert await T.file_list("magnet:?xt=urn:btih:" + HASH, get=get, caches=["https://x/{hash}"]) is None
