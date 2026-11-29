import stat
import time

import pytest

from vid_down.guards.cookies import CookieFileError, expiring_soon, install_cookie_file, parse_cookie_file

NOW = time.time()


def ig(exp=int(NOW + 3 * 86400)):
    return (f"# Netscape HTTP Cookie File\n"
            f".instagram.com\tTRUE\t/\tTRUE\t{exp}\tcsrftoken\tabc\n"
            f"#HttpOnly_.instagram.com\tTRUE\t/\tTRUE\t{exp}\tsessionid\tSECRET\n").encode()


def x():
    return f".twitter.com\tTRUE\t/\tTRUE\t{int(NOW + 99 * 86400)}\tauth_token\tT\n".encode()


def test_parse_instagram():
    info = parse_cookie_file(ig())
    assert info.site == "instagram" and abs(info.session_expires - (NOW + 3 * 86400)) < 2


def test_parse_x_from_twitter_domain():
    assert parse_cookie_file(x()).site == "x"


def test_missing_session_cookie():
    data = f".instagram.com\tTRUE\t/\tTRUE\t{int(NOW)}\tcsrftoken\tabc\n".encode()
    with pytest.raises(CookieFileError) as e:
        parse_cookie_file(data)
    assert "sessionid" in e.value.message


def test_garbage():
    with pytest.raises(CookieFileError):
        parse_cookie_file(b"\xff\xfe nope")
    with pytest.raises(CookieFileError):
        parse_cookie_file(b"hello world\n")


def test_both_sites_ambiguous():
    with pytest.raises(CookieFileError):
        parse_cookie_file(ig() + x())


def test_install_rotates_three_backups(tmp_path):
    d = tmp_path / "secrets"
    for i in range(6):
        data = ig() + f"# v{i}\n".encode()
        install_cookie_file(data, parse_cookie_file(data), d)
    names = sorted(p.name for p in d.iterdir())
    assert names == ["instagram.cookies.txt", "instagram.cookies.txt.bak1", "instagram.cookies.txt.bak2",
                     "instagram.cookies.txt.bak3"]
    main = d / "instagram.cookies.txt"
    assert b"# v5" in main.read_bytes() and b"# v4" in (d / "instagram.cookies.txt.bak1").read_bytes()
    assert stat.S_IMODE(main.stat().st_mode) == 0o600
    assert stat.S_IMODE(d.stat().st_mode) == 0o700


def test_expiring_soon(tmp_path):
    a = tmp_path / "a.txt"; a.write_bytes(ig())
    b = tmp_path / "b.txt"; b.write_bytes(x())
    out = expiring_soon({"instagram": a, "x": b, "missing": tmp_path / "none"}, NOW, 7 * 86400)
    assert [s for s, _ in out] == ["instagram"]


def reddit(name="reddit_session"):
    return (f".reddit.com\tTRUE\t/\tTRUE\t{int(NOW + 30 * 86400)}\t{name}\tR\n"
            f".reddit.com\tTRUE\t/\tTRUE\t{int(NOW + 30 * 86400)}\tcsv\t2\n").encode()


def test_parse_reddit():
    info = parse_cookie_file(reddit())
    assert info.site == "reddit" and info.session_expires is not None


def test_reddit_token_v2_also_counts_as_logged_in():
    assert parse_cookie_file(reddit("token_v2")).site == "reddit"


def test_reddit_without_login_cookie_is_rejected():
    with pytest.raises(CookieFileError) as e:
        parse_cookie_file(reddit("csrf_token"))
    assert "reddit_session" in e.value.message


def test_install_reddit(tmp_path):
    data = reddit()
    p = install_cookie_file(data, parse_cookie_file(data), tmp_path / "s")
    assert p.name == "reddit.cookies.txt"
