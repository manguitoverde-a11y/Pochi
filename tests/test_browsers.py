"""🍪 The boss says which browser the cookies came from; Pochi then looks like that browser (kept current)."""
import datetime as dt
import stat

from pochi import browsers as B
from pochi.engines import gallerydl, ytdlp

DEC16 = dt.date(2026, 12, 16)


def test_every_choice_has_a_button_label():
    assert B.KEYS == ("chrome", "edge", "firefox", "safari", "android", "iphone")
    assert all(B.LABELS[k] for k in B.KEYS)


def test_versions_stay_current_from_the_date():
    assert "Chrome/160.0.0.0" in B.user_agent("chrome", DEC16)           # Chrome 160: mid-December 2026
    assert "Chrome/161.0.0.0" in B.user_agent("chrome", dt.date(2026, 12, 30))   # every 2 weeks
    assert "Chrome/185.0.0.0" in B.user_agent("chrome", dt.date(2027, 12, 1))


def test_each_browser_looks_like_itself():
    ua = {k: B.user_agent(k, DEC16) for k in B.KEYS}
    assert "Windows NT 10.0" in ua["chrome"] and "Edg/" not in ua["chrome"]
    assert ua["edge"].endswith("Edg/160.0.0.0")
    assert "Firefox/" in ua["firefox"] and "rv:" in ua["firefox"]
    assert "Macintosh" in ua["safari"] and "Version/27" in ua["safari"]          # Safari 27 since Sept 2026
    assert "Android" in ua["android"] and "Mobile Safari" in ua["android"]
    assert "iPhone" in ua["iphone"]
    assert len(set(ua.values())) == 6


def test_the_choice_lives_next_to_the_cookies_and_is_private(tmp_path):
    cookies = tmp_path / "instagram.cookies.txt"
    cookies.write_text("x")
    assert B.ua_for_cookies(cookies) is None                              # not asked yet: old behaviour
    B.save_choice(cookies, "firefox")
    assert (tmp_path / "instagram.browser").read_text().strip() == "firefox"
    assert stat.S_IMODE((tmp_path / "instagram.browser").stat().st_mode) == 0o600
    assert "Firefox/" in B.ua_for_cookies(cookies)
    B.forget(cookies)                                                     # new cookies: ask again
    assert B.ua_for_cookies(cookies) is None


def test_a_bad_choice_file_is_ignored(tmp_path):
    cookies = tmp_path / "x.cookies.txt"
    (tmp_path / "x.browser").write_text("netscape 4")
    assert B.ua_for_cookies(cookies) is None
    assert B.ua_for_cookies(None) is None


def test_both_engines_use_the_matching_browser(tmp_path):
    cookies = tmp_path / "reddit.cookies.txt"
    cookies.write_text("x")
    B.save_choice(cookies, "edge")
    g = gallerydl.build_command("https://r/1", tmp_path, cookies=cookies)
    assert any(a.startswith("extractor.user-agent=") and "Edg/" in a for a in g)
    y = ytdlp.build_command("https://r/1", tmp_path, cookies=cookies)
    i = y.index("--add-headers")
    assert y[i + 1].startswith("User-Agent:") and "Edg/" in y[i + 1]


def test_a_given_user_agent_or_impersonation_wins(tmp_path):
    cookies = tmp_path / "reddit.cookies.txt"
    cookies.write_text("x")
    B.save_choice(cookies, "edge")
    g = gallerydl.build_command("https://r/1", tmp_path, cookies=cookies, user_agent="Mine/1")
    assert "extractor.user-agent=Mine/1" in g
    y = ytdlp.build_command("https://r/1", tmp_path, cookies=cookies, impersonate="chrome")
    assert "--add-headers" not in y                                       # impersonation brings its own


def test_no_cookies_no_change(tmp_path):
    assert "--add-headers" not in ytdlp.build_command("https://r/1", tmp_path)
    assert not any("user-agent" in a for a in gallerydl.build_command("https://r/1", tmp_path))


def test_the_question_after_cookies():
    text, rows = B.question("instagram", "Instagram")
    assert "Instagram" in text and "🍪" in text
    datas = [d for row in rows for _, d in row]
    assert datas == [f"ckb:instagram:{k}" for k in B.KEYS]
    assert all(len(d.encode()) <= 64 for d in datas)                     # Telegram's button limit
    assert B.parse_button("ckb:instagram:firefox") == ("instagram", "firefox")
    for bad in ("ckb:instagram:netscape", "ckb:../etc:chrome", "ckb:x", "other"):
        assert B.parse_button(bad) is None
    assert B.chosen_text("Instagram", "android") == "✅ Instagram will look like Chrome on an Android phone."
