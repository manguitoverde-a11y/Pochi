import http.server
import json
import threading

import pytest

from fakes import FakeRunner, tool
from pochi.core.errors import NotFound, TimedOut, ToolFailed, TooLarge, Unsupported
from pochi.engines import gallerydl, ytdlp
from pochi.engines.common import DiskFull, classify_failure
from pochi.engines.http import HttpClient
from pochi.engines.runner import RunResult


def test_ytdlp_url_always_present_with_and_without_cookies(tmp_path):
    for cookies in (None, tmp_path / "c.txt"):
        cmd = ytdlp.build_command("https://youtu.be/a", tmp_path, cookies=cookies)
        assert cmd[-1] == "https://youtu.be/a" and cmd[-2] == "--"
        assert ("--cookies" in cmd) == (cookies is not None)
        assert "-S" in cmd and ytdlp.FORMAT_SORT in cmd and "--write-info-json" in cmd


def test_gallerydl_cookies_update_and_ua(tmp_path):
    cmd = gallerydl.build_command("https://www.instagram.com/p/X/", tmp_path, cookies=tmp_path / "c",
                                  user_agent="UA/1", sleep_request="1.2-2.5")
    assert "cookies-update=true" in cmd and "extractor.user-agent=UA/1" in cmd
    assert cmd[-1].endswith("/p/X/") and "--write-metadata" in cmd and "--sleep-429" not in cmd
    assert "cookies-update=true" not in gallerydl.build_command("u", tmp_path)


def _writer(files, rc=0, stderr=""):
    def run(argv):
        outdir = argv[argv.index("-o") + 1].rsplit("/", 1)[0] if argv[0] == "yt-dlp" else argv[argv.index("-D") + 1]
        import pathlib
        for name, content in files.items():
            (pathlib.Path(outdir) / name).write_text(content)
        return RunResult(rc, "", stderr)
    return run


@pytest.mark.anyio
async def test_ytdlp_parses_files_and_info(tmp_path):
    fake = FakeRunner().add(tool("yt-dlp"), _writer({"abc.mp4": "v", "abc.info.json": json.dumps({"title": "T"})}))
    out = await ytdlp.download(fake, "u", tmp_path, cookies=None, timeout=5)
    assert [p.name for p in out.files] == ["abc.mp4"] and out.info[0]["title"] == "T"


@pytest.mark.anyio
async def test_exit_zero_but_no_media_is_not_found(tmp_path):
    fake = FakeRunner().add(tool("yt-dlp"), _writer({"abc.info.json": "{}"}))
    with pytest.raises(NotFound):
        await ytdlp.download(fake, "u", tmp_path, cookies=None, timeout=5)


@pytest.mark.anyio
async def test_gallerydl_failure_raises(tmp_path):
    fake = FakeRunner().add(tool("gallery-dl"), RunResult(1, "", "[error] HTTP Error 404 Not Found"))
    with pytest.raises(NotFound):
        await gallerydl.download(fake, "u", tmp_path, timeout=5)


@pytest.mark.parametrize("stderr,exc", [
    ("ERROR: Unsupported URL: x", Unsupported), ("ERROR: Private video", NotFound),
    ("Connection reset by peer", ToolFailed), ("OSError: [Errno 28] No space left on device", DiskFull),
    ("weird", ToolFailed)])
def test_classify(stderr, exc):
    assert isinstance(classify_failure("yt-dlp", RunResult(1, "", stderr)), exc)


def test_network_flag():
    assert classify_failure("yt-dlp", RunResult(1, "", "Read timed out")).network
    assert not classify_failure("yt-dlp", RunResult(1, "", "weird")).network


class _H(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/redir":
            self.send_response(302); self.send_header("Location", "/final?x=1"); self.end_headers(); return
        if self.path.startswith("/final"):
            self.send_response(200); self.end_headers(); self.wfile.write(b"ok"); return
        if self.path == "/file":
            self.send_response(200); self.end_headers(); self.wfile.write(b"x" * 5000); return
        self.send_response(404); self.end_headers()

    def log_message(self, *a):
        pass


@pytest.fixture
def server():
    s = http.server.ThreadingHTTPServer(("127.0.0.1", 0), _H)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{s.server_address[1]}"
    s.shutdown()


@pytest.mark.anyio
async def test_http_download_404_and_size(server, tmp_path):
    h = HttpClient()
    p = await h.download(server + "/file", tmp_path / "f.bin", timeout=5, max_bytes=10_000)
    assert p.read_bytes() == b"x" * 5000
    with pytest.raises(NotFound):
        await h.download(server + "/nope", tmp_path / "g.bin", timeout=5, max_bytes=10_000)
    with pytest.raises(TooLarge):
        await h.download(server + "/file", tmp_path / "h.bin", timeout=5, max_bytes=100)
    assert not (tmp_path / "h.bin").exists()


@pytest.mark.anyio
async def test_http_final_url(server):
    assert await HttpClient().final_url(server + "/redir", headers={"User-Agent": "UA"},
                                        cookie_file=None, timeout=5) == server + "/final?x=1"


def test_ytdlp_max_filesize(tmp_path):
    cmd = ytdlp.build_command("https://youtu.be/a", tmp_path, max_bytes=52428800)
    assert cmd[cmd.index("--max-filesize") + 1] == "52428800"


def test_ytdlp_prefers_a_version_that_fits(tmp_path):
    cmd = ytdlp.build_command("https://youtu.be/a", tmp_path, fit_bytes=50 * 1024 * 1024)
    fmt = cmd[cmd.index("-f") + 1]
    assert fmt.startswith("bv*[filesize<?") and fmt.endswith("/bv*+ba/b")
    assert "b[filesize<?" in fmt
    assert "-f" not in ytdlp.build_command("u", tmp_path)


@pytest.mark.anyio
async def test_ytdlp_skipped_for_size_is_too_large(tmp_path):
    fake = FakeRunner().add(tool("yt-dlp"), RunResult(
        0, "[download] File is larger than max-filesize (90000000 bytes > 52428800 bytes). Aborting.", ""))
    with pytest.raises(TooLarge):
        await ytdlp.download(fake, "u", tmp_path, cookies=None, timeout=5, max_bytes=52428800)


def test_ytdlp_impersonate_flag(tmp_path):
    cmd = ytdlp.build_command("https://r/x", tmp_path, impersonate="chrome")
    assert cmd[cmd.index("--impersonate") + 1] == "chrome" and cmd[-1] == "https://r/x"
    assert "--impersonate" not in ytdlp.build_command("https://r/x", tmp_path)


def test_gallerydl_extra_options(tmp_path):
    cmd = gallerydl.build_command("u", tmp_path, extra=["--range", "1-10"])
    assert cmd[-1] == "u" and cmd.index("--range") < cmd.index("--")


BLOCKED = RunResult(1, "", "ERROR: [generic] Unable to download webpage: HTTP Error 403: Forbidden "
                           "(caused by Cloudflare anti-bot challenge)")


@pytest.mark.anyio
async def test_a_blocked_site_gets_one_more_try_looking_like_chrome(tmp_path, monkeypatch):
    """🕵️ A site that blocks non-browsers (403, Cloudflare): one more try as Chrome before giving up."""
    monkeypatch.setattr(ytdlp, "impersonation_available", lambda: True)
    fake = FakeRunner().add(lambda a: "--impersonate" in a, _writer({"abc.mp4": "v"})).add(tool("yt-dlp"), BLOCKED)
    out = await ytdlp.download(fake, "u", tmp_path, cookies=None, timeout=5)
    assert out.files and len(fake.calls) == 2
    assert fake.calls[1][fake.calls[1].index("--impersonate") + 1] == "chrome"


@pytest.mark.anyio
async def test_other_failures_and_a_missing_helper_dont_try_again(tmp_path, monkeypatch):
    monkeypatch.setattr(ytdlp, "impersonation_available", lambda: True)
    fake = FakeRunner().add(tool("yt-dlp"), RunResult(1, "", "ERROR: Unsupported URL: u"))
    with pytest.raises(Unsupported):
        await ytdlp.download(fake, "u", tmp_path, cookies=None, timeout=5)
    assert len(fake.calls) == 1
    monkeypatch.setattr(ytdlp, "impersonation_available", lambda: False)
    fake = FakeRunner().add(tool("yt-dlp"), BLOCKED)
    with pytest.raises(ToolFailed):
        await ytdlp.download(fake, "u", tmp_path / "b", cookies=None, timeout=5)
    assert len(fake.calls) == 1


@pytest.mark.anyio
async def test_already_looking_like_chrome_doesnt_try_twice(tmp_path, monkeypatch):
    monkeypatch.setattr(ytdlp, "impersonation_available", lambda: True)
    fake = FakeRunner().add(tool("yt-dlp"), BLOCKED)
    with pytest.raises(ToolFailed):
        await ytdlp.download(fake, "u", tmp_path, cookies=None, timeout=5, impersonate="chrome")
    assert len(fake.calls) == 1
