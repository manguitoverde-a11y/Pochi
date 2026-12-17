"""🔎 Last try for unknown sites (like V1): read the page and download any video link in it (m3u8, mp4…)."""
from types import SimpleNamespace

import pytest

from helpers import make_ctx
from pochi.core.errors import Unsupported
from pochi.engines.common import EngineOutput
from pochi.sources import generic as G
from pochi.sources.sniff import find_media

PAGE = "https://site.example/watch/42"


def test_the_pages_own_video_tag_comes_first():
    html = """<meta property="og:video" content="https://cdn.example/clip.mp4">
              <script>var s = {"hls":"https:\\/\\/cdn.example\\/live\\/master.m3u8?t=1"}</script>"""
    assert find_media(html, PAGE) == ["https://cdn.example/clip.mp4", "https://cdn.example/live/master.m3u8?t=1"]


def test_streams_before_files_and_bigger_first():
    html = """<video><source src="/v/clip_480.mp4"><source src="/v/clip_1080.mp4"></video>
              <a href="https://cdn.example/a/index.m3u8">x</a> <a href="https://cdn.example/b/stream.mpd">y</a>"""
    assert find_media(html, PAGE) == ["https://cdn.example/a/index.m3u8", "https://cdn.example/b/stream.mpd",
                                      "https://site.example/v/clip_1080.mp4", "https://site.example/v/clip_480.mp4"]


def test_junk_is_skipped():
    html = """<img src="/a.jpg"> blob:https://x/1 data:video/mp4;base64,AAAA
              <source src="https://ads.doubleclick.net/promo.mp4"> <a href="/page.html">"""
    assert find_media(html, PAGE) == []
    assert find_media("same https://c.example/x.mp4 and https://c.example/x.mp4", PAGE) == ["https://c.example/x.mp4"]


@pytest.mark.anyio
async def test_when_both_tools_fail_she_reads_the_page(tmp_path, monkeypatch):
    ctx = make_ctx(tmp_path, None, None, http=SimpleNamespace())
    tried = []

    async def fail(*a, **k):
        raise Unsupported("Unsupported URL")

    async def page(url, **kw):
        return '<video src="https://cdn.example/movie.m3u8"></video>'

    async def ytdlp(runner, url, outdir, **kw):
        tried.append((url, kw.get("headers")))
        outdir.mkdir(parents=True, exist_ok=True)
        f = outdir / "movie.mp4"
        f.write_bytes(b"v")
        return EngineOutput([f], [{"title": "movie"}])

    async def public(url):
        return None
    monkeypatch.setattr(G, "run_with_fallback", fail)
    monkeypatch.setattr(G.gallerydl, "download", fail)
    monkeypatch.setattr(G.ytdlp, "download", ytdlp)
    monkeypatch.setattr(G, "ensure_public", public)
    ctx.http.get_text = page
    res = await G.Generic().fetch(PAGE, tmp_path, ctx)
    assert tried == [("https://cdn.example/movie.m3u8", {"Referer": PAGE})]
    assert [i.kind for i in res.items] == ["video"]


@pytest.mark.anyio
async def test_nothing_on_the_page_keeps_the_first_error(tmp_path, monkeypatch):
    ctx = make_ctx(tmp_path, None, None, http=SimpleNamespace())

    async def fail(*a, **k):
        raise Unsupported("Unsupported URL")

    async def page(url, **kw):
        return "<p>no videos here</p>"
    monkeypatch.setattr(G, "run_with_fallback", fail)
    monkeypatch.setattr(G.gallerydl, "download", fail)
    ctx.http.get_text = page
    with pytest.raises(Unsupported):
        await G.Generic().fetch(PAGE, tmp_path, ctx)


def test_yt_dlp_can_send_the_page_as_referer(tmp_path):
    from pochi.engines.ytdlp import build_command
    cmd = build_command("https://cdn.example/a.m3u8", tmp_path, headers={"Referer": PAGE})
    assert ["--add-headers", f"Referer:{PAGE}"] == cmd[cmd.index("--add-headers"):cmd.index("--add-headers") + 2]


@pytest.mark.anyio
async def test_reading_a_page_stops_at_the_limit(tmp_path):
    import http.server
    import threading
    from pochi.engines.http import HttpClient

    class Page(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            body = ("<p>" + "x" * 5000 + "</p>").encode()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *a):
            pass
    srv = http.server.HTTPServer(("127.0.0.1", 0), Page)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        text = await HttpClient().get_text(f"http://127.0.0.1:{srv.server_port}/", max_bytes=100)
        assert text.startswith("<p>x") and len(text) == 100
    finally:
        srv.shutdown()
