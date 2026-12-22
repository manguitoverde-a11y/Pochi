import asyncio
import re
import logging
from pathlib import Path

import pytest

from helpers import Clock, settings
from pochi.core.errors import NotFound, SessionExpired
from pochi.core.models import FetchResult, Job, MediaItem
from pochi.core.pipeline import Deps, Pipeline
from pochi.core.queue import JobQueue
from pochi.core.router import Router
from pochi.core.scratch import Scratch
from pochi.delivery.telegram import SentFile
from pochi.engines.common import DiskFull
from pochi.engines.runner import SubprocessRunner
from pochi.guards.instagram import InstagramGuard
from pochi.guards.session import SessionState
from pochi.storage.db import Database
from pochi.text import messages as M

pytestmark = pytest.mark.anyio


class FakeSource:
    def __init__(self, name="youtube", behaviour=None):
        self.name = name
        self.behaviour = behaviour or []
        self.calls = []

    def matches(self, url):
        return True

    def normalize(self, url):
        return url.rstrip("/")

    async def fetch(self, url, workdir, ctx):
        self.calls.append(workdir)
        b = self.behaviour.pop(0) if self.behaviour else "ok"
        if isinstance(b, type) and issubclass(b, Exception):
            raise b()                     # built during the job, like real errors
        if isinstance(b, Exception):
            raise b
        if b == "sleep":
            await asyncio.sleep(5)
        p = workdir / "a.jpg"
        p.parent.mkdir(parents=True, exist_ok=True)
        if b == "huge":
            p = workdir / "a.mp3"
            with open(p, "wb") as f:
                f.truncate(50 * 1024 * 1024 + 1)
            return FetchResult([MediaItem(p, "audio")], "cap", self.name)
        if b == "video":                  # a real little video with sound (needs ffmpeg)
            import subprocess
            v = workdir / "1234567.mp4"
            subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "testsrc=size=160x120:rate=10:duration=2",
                            "-f", "lavfi", "-i", "sine=duration=2", "-c:v", "libx264", "-c:a", "aac", "-shortest",
                            str(v)], check=True)
            return FetchResult([MediaItem(v, "video")], "cap", self.name)
        p.write_bytes(b"\xff\xd8\xff\xe0" + b"fake jpeg")   # starts like a real JPEG
        if b == "album":
            q = workdir / "b.jpg"
            q.write_bytes(b"\xff\xd8\xff\xe0" + b"fake jpeg 2")
            return FetchResult([MediaItem(p, "photo"), MediaItem(q, "photo")], "cap", self.name)
        return FetchResult([MediaItem(p, "photo")], "cap", self.name)


class FakeApi:
    def __init__(self):
        self.sent, self.cached = [], []

    async def send_one(self, chat_id, item, caption, as_document=False):
        from pochi.delivery.telegram import spoiler_var
        self.sent.append(item.path.name)
        self.captions = getattr(self, "captions", []) + [caption]
        self.spoilers = getattr(self, "spoilers", []) + [spoiler_var.get()]
        return SentFile(item.kind, "FID")

    async def send_group(self, chat_id, items, caption):
        return [await self.send_one(chat_id, i, None) for i in items]

    async def send_cached_one(self, chat_id, f, caption):
        self.cached.append(f.file_id)

    async def send_cached_group(self, chat_id, files, caption):
        self.cached += [f.file_id for f in files]

    async def send_text(self, chat_id, text, reply_to=None):
        self.texts = getattr(self, "texts", []) + [(chat_id, text)]

    async def edit_text(self, chat_id, message_id, text):
        self.edits = getattr(self, "edits", []) + [(message_id, text)]

    async def delete(self, chat_id, message_id):
        pass


class FakeStatus:
    def __init__(self):
        self.events = []

    async def stage(self, job, stage):
        self.events.append(("stage", stage))

    async def waiting(self, job, text):
        self.events.append(("waiting", text))

    async def done(self, job):
        self.events.append(("done",))

    async def failed(self, job, text):
        self.events.append(("failed", text))


def roomy(deps):
    """Tests that run real ffmpeg get a realistic time limit (the default 0.5 s is for the timeout tests)."""
    import dataclasses
    deps.settings = dataclasses.replace(deps.settings, timeout_job_s=60)


class FakeNotifier:
    def __init__(self):
        self.msgs = []

    async def admin(self, text):
        self.msgs.append(text)

    async def for_a_while(self, text, hours=6):
        self.msgs.append(text)


async def fake_resolve(host):
    if host in ("192.168.1.1",):
        return [host]
    return ["93.184.216.34"]   # every test host looks public


@pytest.fixture(autouse=True)
def no_real_ffmpeg_for_details(monkeypatch):
    """These jobs use fake files and a 0.5 s limit: skip reading video details (tested in test_details.py)."""
    import pochi.core.pipeline as pl

    async def same(ctx, item):
        return item
    monkeypatch.setattr(pl, "add_details", same)


@pytest.fixture
async def env(tmp_path):
    db = await Database.open(tmp_path / "p.db")
    clock = Clock()
    s = settings(tmp_path, timeout_job_s=0.5)
    (tmp_path / "ram").mkdir()
    sessions = SessionState(db, clock)
    src = FakeSource()
    deps = Deps(db=db, queue=JobQueue(db, clock), router=Router([src]), runner=SubprocessRunner(), http=None,
                ig_guard=InstagramGuard(db, sessions, s, clock=clock), sessions=sessions, api=FakeApi(),
                status=FakeStatus(), notifier=FakeNotifier(),
                scratch=Scratch(s.ram_scratch, s.overflow_dir, 0), settings=s, clock=clock,
                resolve=fake_resolve)
    yield deps, src, tmp_path
    await db.close()


def link(url="https://y/1", site="youtube"):
    return Job(id="ABC123", user_id=5, chat_id=5, message_id=1, kind="link", payload={"url": url}, site=site)


async def run(deps, job):
    await deps.queue.enqueue(job)
    claimed = await deps.queue.claim_next(lambda j: asyncio.sleep(0, True))
    await Pipeline(deps).run(claimed)


def job_dirs(tmp_path):
    return [p for root in (tmp_path / "ram", tmp_path / "data" / "overflow") if root.exists()
            for p in root.iterdir()]


async def test_success_cleans_up_and_caches(env):
    deps, src, tmp = env
    await run(deps, link())
    assert job_dirs(tmp) == [] and deps.status.events[-1] == ("done",)
    assert ("stage", "sending_photo") in deps.status.events
    assert await deps.db.cache_get("https://y/1") == ([{"kind": "photo", "file_id": "FID"}], "cap")
    assert await deps.db.stats_for(5) == {"youtube": (1, 0)}
    assert await deps.queue.counts() == (0, 0)


async def test_failure_cleans_up_and_reports(env):
    deps, src, tmp = env
    src.behaviour = [NotFound("gone")]
    await run(deps, link())
    assert deps.status.events[-1] == ("failed", NotFound().user_message) and job_dirs(tmp) == []
    rows = await deps.db.fetchall("SELECT type, message FROM errors")
    assert rows[0]["type"] == "NotFound"
    assert await deps.db.stats_for(5) == {"youtube": (0, 1)}


async def test_unexpected_exception_is_bug_message(env, caplog):
    deps, src, tmp = env
    src.behaviour = [ZeroDivisionError("boom")]
    with caplog.at_level(logging.ERROR):
        await run(deps, link())
    assert deps.status.events[-1] == ("failed", "i tripped and fell 💫 (job ABC123)")
    assert "ZeroDivisionError" in caplog.text and job_dirs(tmp) == []


async def test_cache_hit_skips_source(env):
    deps, src, tmp = env
    await run(deps, link("https://y/1/"))
    deps2_job = link("https://y/1")
    deps2_job.id = "DEF456"
    await run(deps, deps2_job)
    assert len(src.calls) == 1 and deps.api.cached == ["FID"]


async def test_session_expired_notifies_admin_once(env):
    deps, src, tmp = env
    src.behaviour = [SessionExpired("instagram", first_detection=True), SessionExpired("instagram")]
    await run(deps, link())
    j = link(); j.id = "JOB002"
    await run(deps, j)
    assert len(deps.notifier.msgs) == 1 and "/cookies" in deps.notifier.msgs[0]
    assert deps.status.events[-1][1]== M.SITE_PAUSED.format(site="Insta")


async def test_disk_full_retries_on_overflow(env):
    deps, src, tmp = env
    src.behaviour = [DiskFull("full"), "ok"]
    await run(deps, link())
    assert deps.status.events[-1] == ("done",)
    assert "overflow" in str(src.calls[1]) and "ram" in str(src.calls[0])


async def test_disk_full_not_retried_for_instagram(env):
    deps, src, tmp = env
    src.behaviour = [DiskFull("full"), "ok"]
    await run(deps, link(site="instagram"))
    assert len(src.calls) == 1 and deps.status.events[-1][0] == "failed"


async def test_too_large(env):
    deps, src, tmp = env
    src.behaviour = ["huge"]
    await run(deps, link())
    first, real = deps.status.events[-1][1].split("\n")
    assert first == M.TOO_BIG.format(limit=50) and "MB" in real and deps.api.sent == []   # + how big it really was


async def test_job_timeout(env):
    from pochi.text import pochi
    deps, src, tmp = env
    src.behaviour = ["sleep"]
    await run(deps, link())
    kind, text = deps.status.events[-1]
    assert kind == "failed" and text in [l.format(mins=1) for l in pochi.TIMED_OUT]   # the real minutes, not a guess
    assert job_dirs(tmp) == []


class SlowSquish(FakeSource):
    """Reports 'compressing' and then works longer than the base job limit."""

    async def fetch(self, url, workdir, ctx):
        self.calls.append(workdir)
        await ctx.report("compressing")
        await asyncio.sleep(0.8)
        p = workdir / "a.jpg"
        p.write_bytes(b"\xff\xd8\xff\xe0" + b"fake jpeg")
        return FetchResult([MediaItem(p, "photo")], "cap", self.name)


async def test_squishing_gets_extra_time_beyond_the_base_limit(env):
    import dataclasses
    deps, src, tmp = env
    deps.settings = dataclasses.replace(deps.settings, timeout_job_s=0.4, timeout_compress_extra_s=3)
    deps.router = Router([SlowSquish("youtube")])
    await run(deps, link())
    assert deps.status.events[-1] == ("done",)


async def test_live_gets_its_recording_time_plus_extra(env, monkeypatch):
    import dataclasses
    import pochi.core.pipeline as pl
    from pochi.engines.streamlink import LiveRecording
    deps, src, tmp = env
    deps.settings = dataclasses.replace(deps.settings, timeout_job_s=0.3, timeout_live_extra_s=0.5)

    async def slow_record(runner, url, workdir, seconds, stop=None):
        await asyncio.sleep(0.6)                       # longer than the 0.3 s base limit
        raise pl.InvalidInput("not live")
    monkeypatch.setattr(pl, "record_live", slow_record)
    job = live_job(1)                                   # 1 s recording + 0.5 s extra
    await run(deps, job)
    assert deps.status.events[-1] == ("failed", "not live")  # stopped by its own answer, not the clock


async def test_worker_skips_paced_instagram(env):
    deps, src, tmp = env
    await deps.ig_guard.end_request()   # instagram now pacing
    order = []
    ig = link("https://i/1", "instagram"); ig.id = "IG0001"
    yt = link("https://y/2", "youtube"); yt.id = "YT0001"
    await deps.queue.enqueue(ig); await deps.queue.enqueue(yt)
    p = Pipeline(deps)
    orig = p.run

    async def spy(job):
        order.append(job.id)
        await orig(job)
    p.run = spy
    stop = asyncio.Event()
    task = asyncio.create_task(p.worker_loop(stop))
    for _ in range(50):
        await asyncio.sleep(0.02)
        if order:
            break
    stop.set(); deps.queue.wakeup.set()
    await asyncio.wait_for(task, 2)
    assert order == ["YT0001"]


async def test_trim_job_uses_downloaded_file(env, monkeypatch):
    deps, src, tmp = env
    import pochi.core.pipeline as pl

    async def fake_download(file_id, dest):
        dest.write_bytes(b"x")
        return dest
    deps.api.download_file = fake_download

    async def fake_probe(runner, path, timeout):
        from pochi.processors.probe import ProbeInfo
        return ProbeInfo("h264", "aac", 5.0, 1, 1, 1, "mp4")

    async def fake_trim(ctx, path, spec, duration, info=None):
        out = path.with_name("t.mp4"); out.write_bytes(b"y")
        assert (spec.start, spec.end, duration) == (1, 2, 5.0)
        return MediaItem(out, "video")
    monkeypatch.setattr(pl, "probe", fake_probe)
    monkeypatch.setattr(pl, "trim", fake_trim)
    job = Job(id="TRIM01", user_id=5, chat_id=5, message_id=1, kind="trim",
              payload={"file_id": "F", "file_size": 10, "start": 1, "end": 2, "exact": False}, site="local")
    await run(deps, job)
    assert deps.status.events[-1] == ("done",) and deps.api.sent == ["POCHITRIM01.mp4"] and job_dirs(tmp) == []


def test_scratch_wipe_leftovers(tmp_path):
    s = Scratch(tmp_path / "ram", tmp_path / "ov", 0)
    (tmp_path / "ram").mkdir()
    s.job_dir("A"); s.job_dir("B", force_overflow=True)
    (tmp_path / "ram" / "keep.txt").write_text("x")
    assert s.wipe_leftovers() == 2
    assert [p.name for p in (tmp_path / "ram").iterdir()] == ["keep.txt"]


def test_scratch_overflow_when_expected_too_big_or_ram_missing(tmp_path):
    s = Scratch(tmp_path / "ram", tmp_path / "ov", 0)
    assert "ov" in str(s.job_dir("A"))          # ram root missing
    (tmp_path / "ram").mkdir()
    assert "ram" in str(s.job_dir("B", expected_size=1))
    assert "ov" in str(s.job_dir("C", expected_size=10**18))


async def test_shutdown_mid_job_leaves_it_for_recovery(env):
    deps, src, tmp = env
    deps.settings.__dict__  # frozen dataclass; timeout already 0.5 so use a short sleep-free cancel
    src.behaviour = ["sleep"]
    job = link()
    await deps.queue.enqueue(job)
    claimed = await deps.queue.claim_next(lambda j: asyncio.sleep(0, True))
    task = asyncio.create_task(Pipeline(deps).run(claimed))
    await asyncio.sleep(0.05)
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task
    assert await deps.queue.counts() == (0, 1)      # still "running", not failed
    assert (await deps.queue.recover()).failed == []
    assert await deps.queue.counts() == (1, 0)      # back in the queue for one more try
    assert job_dirs(tmp) == []


async def test_each_step_is_logged_with_sizes(env, caplog):
    deps, src, tmp = env
    with caplog.at_level(logging.INFO):
        await run(deps, link())
    text = caplog.text
    assert "https://y/1" not in text                      # links are never logged by the pipeline
    for needle in ("==> New job: YouTube link from user 5", "Downloaded 1 file",
                   "Uploading 1 file", "Uploaded in", "<== Done in"):
        assert needle in text, needle


async def test_pipeline_stops_presence_even_on_shutdown(env):
    deps, src, tmp = env
    stopped = []

    async def stop(job):
        stopped.append(job.id)
    deps.status.stop = stop
    src.behaviour = ["sleep"]
    job = link()
    await deps.queue.enqueue(job)
    claimed = await deps.queue.claim_next(lambda j: asyncio.sleep(0, True))
    task = asyncio.create_task(Pipeline(deps).run(claimed))
    await asyncio.sleep(0.05)
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task
    assert stopped == ["ABC123"]


async def test_delivery_updates_user_totals(env):
    deps, src, tmp = env
    await run(deps, link())
    p = await deps.db.user_profile(5)
    assert p["downloads"] == 1 and p["images"] == 1 and p["videos"] == 0 and p["bytes"] > 0
    again = link(); again.id = "AGAIN1"
    await run(deps, again)                         # served from cache: counted, nothing downloaded
    p2 = await deps.db.user_profile(5)
    assert p2["downloads"] == 2 and p2["images"] == 2 and p2["bytes"] == p["bytes"]



async def test_finished_jobs_leave_no_trace(env):
    deps, src, tmp = env
    await run(deps, link())
    j = link(); j.id = "FAIL01"
    src.behaviour = [NotFound("gone")]
    await run(deps, j)
    assert await deps.db.fetchall("SELECT id FROM jobs") == []



async def test_local_network_link_is_refused_before_downloading(env):
    deps, src, tmp = env
    await run(deps, link("http://192.168.1.1/admin"))
    assert src.calls == [] and deps.status.events[-1][1] == "no private network links, cutie 🥺"


async def test_stale_cached_file_is_downloaded_again(env):
    from pochi.delivery.telegram import PermanentSendError
    deps, src, tmp = env
    await run(deps, link())                                  # caches file_id "FID"

    async def broken(chat_id, f, caption):                   # new bot token: old file_ids are rejected
        raise PermanentSendError("Bad Request: wrong file identifier/HTTP URL specified")
    deps.api.send_cached_one = broken
    again = link(); again.id = "AGAIN2"
    await run(deps, again)
    assert len(src.calls) == 2 and deps.status.events[-1] == ("done",)
    assert await deps.db.cache_get("https://y/1") is not None   # re-cached with the fresh upload


def test_scratch_falls_back_when_ram_is_not_writable(tmp_path, monkeypatch, caplog):
    import logging
    ram = tmp_path / "ram"
    ram.mkdir()
    s = Scratch(ram, tmp_path / "ov", 0)
    real_mkdir = Path.mkdir

    def mkdir(self, *a, **kw):
        if self.parent == ram:
            raise PermissionError(13, "Permission denied", str(self))
        return real_mkdir(self, *a, **kw)
    monkeypatch.setattr(Path, "mkdir", mkdir)
    with caplog.at_level(logging.WARNING):
        d = s.job_dir("X")
    assert d.parent == tmp_path / "ov" and d.is_dir()
    assert "not writable" in caplog.text


class PrefsStub:
    def __init__(self, **values):
        self.values = values

    async def get(self, user_id, key):
        from pochi.bot.prefs import DEFAULTS
        return self.values.get(key, DEFAULTS[key])

    async def persona(self, user_id):
        return self.values.get("persona", "pochi")


class SlideshowSource(FakeSource):
    async def fetch(self, url, workdir, ctx):
        self.calls.append(workdir)
        workdir.mkdir(parents=True, exist_ok=True)
        jpg = workdir / "a_01.jpg"
        jpg.write_bytes(b"\xff\xd8\xff\xe0" + b"fake")
        mp3 = workdir / "a_02.mp3"
        mp3.write_bytes(b"ID3 fake")
        return FetchResult([MediaItem(jpg, "photo"), MediaItem(mp3, "audio")], "cap", "tiktok")


async def test_tiktok_slideshow_music_follows_the_setting(env):
    deps, src, tmp = env
    deps.router = Router([SlideshowSource("tiktok")])
    deps.prefs = PrefsStub(tiktok_music=False)
    await run(deps, link("https://t/1", site="tiktok"))
    assert deps.api.sent == ["POCHIABC123.jpg"]
    deps.prefs = PrefsStub(tiktok_music=True)
    j = link("https://t/1", site="tiktok"); j.id = "MUSIC1"
    await run(deps, j)                         # cached copy has no music -> download again with it
    assert deps.api.sent[-2:] == ["POCHIMUSIC1-1.jpg", "POCHIMUSIC1-2.mp3"]


class DeletingApi(FakeApi):
    def __init__(self):
        super().__init__()
        self.deleted = []

    async def delete(self, chat_id, message_id):
        self.deleted.append(message_id)


async def test_link_message_is_deleted_after_delivery_when_set(env):
    deps, src, tmp = env
    deps.api = DeletingApi()
    deps.prefs = PrefsStub(delete_link=True)
    await run(deps, link())
    assert deps.api.deleted == [1]


async def test_link_message_kept_when_setting_off_or_on_failure(env):
    deps, src, tmp = env
    deps.api = DeletingApi()
    deps.prefs = PrefsStub(delete_link=False)
    await run(deps, link())
    deps.prefs = PrefsStub(delete_link=True)
    src.behaviour = [NotFound("gone")]
    j = link("https://y/2"); j.id = "FAIL02"
    await run(deps, j)
    assert deps.api.deleted == []


async def test_link_message_waits_for_the_other_links_in_it(env):
    deps, src, tmp = env
    deps.api = DeletingApi()
    deps.prefs = PrefsStub(delete_link=True)
    a, b = link("https://y/a"), link("https://y/b")
    a.id, b.id = "JOBAAA", "JOBBBB"
    await deps.queue.enqueue(a); await deps.queue.enqueue(b)
    p = Pipeline(deps)
    await p.run(await deps.queue.claim_next(lambda j: asyncio.sleep(0, True)))
    assert deps.api.deleted == []              # the second link from the same message is still queued
    await p.run(await deps.queue.claim_next(lambda j: asyncio.sleep(0, True)))
    assert deps.api.deleted == [1]


async def test_share_is_offered_after_delivery(env):
    deps, src, tmp = env
    offers = []

    class SharingStub:
        async def offer(self, user_id, chat_id, files, caption, message_ids):
            offers.append((user_id, [f.file_id for f in files], caption))
    deps.sharing = SharingStub()
    await run(deps, link())
    j = link(); j.id = "CACHE9"
    await run(deps, j)                         # a cached delivery can be shared too
    assert offers == [(5, ["FID"], "cap"), (5, ["FID"], "cap")]



async def test_failure_summary_line(env, caplog):
    deps, src, tmp = env
    src.behaviour = [NotFound("gone")]
    with caplog.at_level(logging.INFO):
        await run(deps, link())
    assert "<== Failed after" in caplog.text and "post deleted, private or region-locked" in caplog.text


async def test_job_lines_use_the_person_name_when_known(env, caplog):
    deps, src, tmp = env
    await deps.db.user_seen(5, now=1.0, name="Ana")
    with caplog.at_level(logging.INFO):
        await run(deps, link())
    assert "==> New job: YouTube link from Ana" in caplog.text


async def test_job_messages_use_the_senders_personality(env):
    from pochi.text import messages as M, normal, pochi
    deps, src, tmp = env
    deps.prefs = PrefsStub(persona="normal")
    src.behaviour = [NotFound]
    await run(deps, link())
    assert deps.status.events[-1] == ("failed", normal.NOT_FOUND[0])
    assert M.NOT_FOUND == pochi.NOT_FOUND[0]          # back to the default once the job is over


async def test_spoiler_setting_blurs_this_persons_media_only(env):
    from pochi.delivery.telegram import spoiler_var
    deps, src, tmp = env
    deps.prefs = PrefsStub(spoiler=True)
    await run(deps, link())
    assert deps.api.spoilers and all(deps.api.spoilers)
    assert spoiler_var.get() is False          # back to normal once the job is over


async def test_no_spoiler_by_default(env):
    deps, src, tmp = env
    await run(deps, link())
    assert deps.api.spoilers and not any(deps.api.spoilers)


def audio_link(url="https://y/1"):
    return Job(id="AUD123", user_id=5, chat_id=5, message_id=1, kind="link", payload={"url": url, "audio": True},
               site="youtube")


async def test_files_are_named_after_the_job(env):
    deps, src, tmp = env
    await run(deps, link())
    assert deps.api.sent == ["POCHIABC123.jpg"]


async def test_audio_link_sends_an_mp3(env):
    deps, src, tmp = env
    roomy(deps)
    src.behaviour = ["video"]
    await run(deps, audio_link())
    assert deps.api.sent == ["POCHIAUD123.mp3"] and deps.status.events[-1][0] == "done"


async def test_audio_of_a_photo_post_says_there_is_no_sound(env):
    deps, src, tmp = env
    await run(deps, audio_link())
    assert deps.status.events[-1] == ("failed", M.NO_AUDIO)


async def test_audio_and_video_of_the_same_link_are_cached_separately(env):
    deps, src, tmp = env
    roomy(deps)
    src.behaviour = ["video", "video"]
    await run(deps, link())                       # video cached under the link
    await run(deps, audio_link())                 # must not get the cached video back
    assert len(src.calls) == 2 and deps.api.sent[-1].endswith(".mp3")


def live_job(seconds=60):
    return Job(id="LIVE01", user_id=5, chat_id=5, message_id=1, kind="live",
               payload={"url": "https://twitch.tv/somebody", "seconds": seconds}, site="live")


async def test_live_recording_is_sent_as_a_video(env, monkeypatch):
    import subprocess
    import pochi.core.pipeline as pl
    deps, src, tmp = env
    roomy(deps)
    seen = {}

    async def fake_record(runner, url, workdir, seconds, stop=None):
        seen.update(url=url, seconds=seconds)
        out = workdir / "live.ts"
        subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "testsrc=size=160x120:rate=10:duration=2",
                        "-f", "lavfi", "-i", "sine=duration=2", "-c:v", "libx264", "-c:a", "aac", "-shortest",
                        "-f", "mpegts", str(out)], check=True)
        from pochi.engines.streamlink import LiveRecording
        return LiveRecording(out, "Somebody", "late stream")
    monkeypatch.setattr(pl, "record_live", fake_record)
    await run(deps, live_job(60))
    assert seen == {"url": "https://twitch.tv/somebody", "seconds": 60}
    assert deps.api.sent == ["POCHILIVE01.mp4"] and deps.status.events[-1] == ("done",)
    assert deps.api.captions[-1] == "🟪 <b>somebody</b> • <code>LIVE</code>\n<i>late stream</i>"   # the link's name
    assert any(e == ("stage", "recording") for e in deps.status.events)


async def test_offline_channel_says_not_live(env, monkeypatch):
    import pochi.core.pipeline as pl
    from pochi.core.errors import InvalidInput
    deps, src, tmp = env

    async def offline(runner, url, workdir, seconds, stop=None):
        raise InvalidInput(M.NOT_LIVE)
    monkeypatch.setattr(pl, "record_live", offline)
    await run(deps, live_job())
    assert deps.status.events[-1] == ("failed", M.NOT_LIVE)


async def test_live_links_to_private_networks_are_refused(env, monkeypatch):
    import pochi.core.pipeline as pl
    deps, src, tmp = env
    called = []

    async def rec(*a):
        called.append(a)
    monkeypatch.setattr(pl, "record_live", rec)
    job = live_job(); job.payload["url"] = "http://192.168.1.1/stream"
    await run(deps, job)
    assert not called and deps.status.events[-1] == ("failed", M.PRIVATE_NETWORK)


@pytest.mark.parametrize("url", ["https://www.twitch.tv/somebody", "https://kick.com/somebody",
                                 "https://m.twitch.tv/somebody/"])
async def test_plain_channel_link_points_to_live(env, url):
    deps, src, tmp = env
    await run(deps, link(url, site="twitch_clips"))
    assert deps.status.events[-1] == ("failed", M.TRY_LIVE) and src.calls == []


def test_clip_and_vod_links_are_not_channels():
    from pochi.engines.streamlink import is_live_channel
    assert is_live_channel("https://twitch.tv/somebody") and is_live_channel("https://kick.com/abc")
    assert is_live_channel("https://www.tiktok.com/@somebody/live") and is_live_channel("https://tiktok.com/@a.b/live/")
    for url in ("https://twitch.tv/somebody/clip/Abc", "https://clips.twitch.tv/Abc", "https://twitch.tv/videos/123",
                "https://twitch.tv/directory", "https://www.youtube.com/watch?v=x", "https://kick.com/abc/clips",
                "https://www.tiktok.com/@somebody/video/123", "https://www.tiktok.com/@somebody"):
        assert not is_live_channel(url), url


async def test_lanes_split_live_from_everything_else(env):
    deps, src, tmp = env
    p = Pipeline(deps)
    await deps.queue.enqueue(live_job())
    await deps.queue.enqueue(link())
    main = await deps.queue.claim_next(p.ready_for("main"))
    live = await deps.queue.claim_next(p.ready_for("live"))
    assert main.kind == "link" and live.kind == "live"
    assert await deps.queue.claim_next(p.ready_for("main")) is None


async def test_torrents_have_their_own_line(env):
    """🏴‍☠️ A finished torrent's download never holds up friends' links (and the other way round)."""
    deps, src, tmp = env
    p = Pipeline(deps)
    t = Job(id="TOR001", user_id=5, chat_id=5, message_id=1, kind="link",
            payload={"url": "https://www.seedr.cc/folder/7"}, site="torrent")
    await deps.queue.enqueue(t)
    await deps.queue.enqueue(link())
    assert (await deps.queue.claim_next(p.ready_for("main"))).site != "torrent"
    assert (await deps.queue.claim_next(p.ready_for("torrent"))).id == "TOR001"
    assert await deps.queue.claim_next(p.ready_for("live")) is None


async def test_heavy_ffmpeg_work_never_runs_twice_at_once(env):
    deps, src, tmp = env
    p = Pipeline(deps)
    inside, peak = 0, 0

    async def heavy():
        nonlocal inside, peak
        async with p.heavy:
            inside += 1
            peak = max(peak, inside)
            await asyncio.sleep(0.02)
            inside -= 1
    await asyncio.gather(heavy(), heavy(), heavy())
    assert peak == 1


class RateLimitedSource(FakeSource):
    """Instagram says 'slow down' in the middle of the download."""

    async def fetch(self, url, workdir, ctx):
        self.calls.append(workdir)
        await ctx.ig_guard.inspect("Please wait a few minutes before you try again")


async def test_instagram_rate_limit_puts_the_job_back_in_line(env):
    deps, src, tmp = env
    deps.router = Router([RateLimitedSource("instagram")])
    job = link("https://instagram.com/p/x", site="instagram")
    await run(deps, job)
    row = await deps.db.fetchone("SELECT status FROM jobs WHERE id=?", (job.id,))
    assert row["status"] == "queued"                                   # kept, not failed
    kind, text = deps.status.events[-1]
    assert kind == "waiting" and "#1" in text
    assert not any(e[0] == "failed" for e in deps.status.events)


async def test_instagram_gives_up_after_many_tries(env):
    deps, src, tmp = env
    deps.router = Router([RateLimitedSource("instagram")])
    job = link("https://instagram.com/p/x", site="instagram")
    await deps.queue.enqueue(job)
    await deps.db.execute("UPDATE jobs SET attempts=5 WHERE id=?", (job.id,))
    claimed = await deps.queue.claim_next(lambda j: asyncio.sleep(0, True))
    await Pipeline(deps).run(claimed)
    assert deps.status.events[-1][0] == "failed"


async def test_waiting_instagram_messages_get_a_fresh_arrival_time(env):
    from pochi.core.errors import SiteCoolingDown
    deps, src, tmp = env
    p = Pipeline(deps)
    for n in (1, 2):
        j = link(f"https://instagram.com/p/{n}", site="instagram"); j.id = f"IG000{n}"; j.status_message_id = 100 + n
        await deps.queue.enqueue(j)
    with pytest.raises(SiteCoolingDown):
        await deps.ig_guard.inspect("Please wait a few minutes before you try again")
    assert await p.refresh_ig_waits() == 2
    assert [m for m, _ in deps.api.edits] == [101, 102]
    assert all(re.search(r"\d\d:\d\d", t) for _, t in deps.api.edits)   # a clock time in every message
    assert await p.refresh_ig_waits() == 0                     # nothing changed: no edits
    await deps.queue.claim_next(lambda j: asyncio.sleep(0, True))
    deps.clock.advance(3600)
    await p.refresh_ig_waits()
    assert 101 not in [m for m, _ in deps.api.edits[2:]]       # already downloading: left alone


async def test_photos_are_sent_with_the_photo_state(env):
    deps, src, tmp = env
    await run(deps, link())                          # FakeSource sends one photo
    stages = [e[1] for e in deps.status.events if e[0] == "stage"]
    assert stages[0] == "checking" and "sending_photo" in stages


async def test_every_job_leaves_a_timing_record_without_links_or_names(env):
    deps, src, tmp = env
    await run(deps, link("https://y/secret-link"))
    [m] = await deps.db.metrics_since(0)
    assert m["site"] == "youtube" and m["ok"] == 1 and m["files"] == 1 and m["total_s"] >= 0
    assert "secret" not in str(dict(m)) and "user" not in " ".join(m.keys())


async def test_failed_job_records_the_reason(env):
    deps, src, tmp = env
    src.behaviour = [NotFound]
    await run(deps, link())
    [m] = await deps.db.metrics_since(0)
    assert m["ok"] == 0 and m["error"]


async def test_boss_hears_when_a_site_keeps_failing_but_only_once(env):
    deps, src, tmp = env
    src.behaviour = [NotFound] * 4
    for n in range(4):
        j = link(f"https://y/{n}"); j.id = f"BRK00{n}"
        await run(deps, j)
    alerts = [m for m in deps.notifier.msgs if "times in a row" in m]
    assert len(alerts) == 1 and "YouTube" in alerts[0] and "/update" in alerts[0]


async def test_milestones_are_announced_once_and_not_for_old_totals(env):
    deps, src, tmp = env
    await deps.db.execute("INSERT INTO users(user_id, downloads) VALUES (9, 120)")   # old totals already past 100
    await run(deps, link())                                                       # first job: only notes the total
    assert not [m for m in deps.notifier.msgs if "🎉" in m]
    await deps.db.execute("UPDATE users SET downloads=498 WHERE user_id=9")
    j = link("https://y/2"); j.id = "MILE02"
    await run(deps, j)                                                            # 498 + 2 = 500
    j = link("https://y/3"); j.id = "MILE03"
    await run(deps, j)                                                            # 501: nothing new
    party = [m for m in deps.notifier.msgs if "🎉" in m]
    assert len(party) == 1 and "500" in party[0]


async def test_friends_get_their_own_milestones_in_their_personality(env):
    from pochi.text import normal
    deps, src, tmp = env
    deps.prefs = PrefsStub(persona="normal")
    await deps.db.execute("INSERT INTO users(user_id, downloads) VALUES (5, 20)")   # already past 10
    await run(deps, link())                                                         # 21: notes it, no party
    assert not getattr(deps.api, "texts", [])
    await deps.db.execute("UPDATE users SET downloads=49 WHERE user_id=5")
    j = link("https://y/2"); j.id = "FRND02"
    await run(deps, j)                                                              # 50 🎉
    assert deps.api.texts == [(5, normal.MILESTONE[0].format(n="50"))]


async def test_milestone_messages_can_be_turned_off(env):
    deps, src, tmp = env
    deps.prefs = PrefsStub(milestones=False)
    await deps.db.execute("INSERT INTO users(user_id, downloads) VALUES (5, 5)")
    await run(deps, link())
    await deps.db.execute("UPDATE users SET downloads=9 WHERE user_id=5")
    j = link("https://y/2"); j.id = "FRND03"
    await run(deps, j)
    assert not getattr(deps.api, "texts", [])


async def test_edit_command_message_is_deleted_after_delivery_too(env, monkeypatch):
    """/convert, /trim, /audio: the message with the command goes away once the result arrives, like links."""
    deps, src, tmp = env
    import pochi.core.pipeline as pl
    deps.api = DeletingApi()

    async def fake_download(file_id, dest):
        dest.write_bytes(b"x")
        return dest
    deps.api.download_file = fake_download

    async def fake_convert(ctx, path):
        out = path.with_name("c.mp4"); out.write_bytes(b"y")
        return MediaItem(out, "video")
    monkeypatch.setattr(pl, "convert", fake_convert)
    deps.prefs = PrefsStub(delete_link=True)
    job = Job(id="CONV01", user_id=5, chat_id=5, message_id=7, kind="convert",
              payload={"file_id": "F", "file_size": 10}, site="local")
    await run(deps, job)
    assert deps.api.deleted == [7]


async def test_your_own_video_replied_to_is_deleted_too(env, monkeypatch):
    """/trim as a reply to a video you uploaded: both go once the result arrives (Pochi's own videos stay)."""
    deps, src, tmp = env
    import pochi.core.pipeline as pl
    deps.api = DeletingApi()

    async def fake_download(file_id, dest):
        dest.write_bytes(b"x")
        return dest
    deps.api.download_file = fake_download

    async def fake_convert(ctx, path):
        out = path.with_name("c.mp4"); out.write_bytes(b"y")
        return MediaItem(out, "video")
    monkeypatch.setattr(pl, "convert", fake_convert)
    deps.prefs = PrefsStub(delete_link=True)
    job = Job(id="CONV02", user_id=5, chat_id=5, message_id=7, kind="convert",
              payload={"file_id": "F", "file_size": 10, "source_message_id": 6}, site="local")
    await run(deps, job)
    assert sorted(deps.api.deleted) == [6, 7]


class SizedApi(FakeApi):
    """Telegram reports the size of what it got."""
    def __init__(self):
        super().__init__()
        self.buttons = []

    async def send_one(self, chat_id, item, caption, as_document=False):
        await super().send_one(chat_id, item, caption, as_document)
        return SentFile(item.kind, "FID", 77, size=100_000_000)

    async def add_buttons(self, chat_id, message_id, rows):
        self.buttons.append((message_id, rows))


async def test_big_videos_get_the_whatsapp_button_in_big_mode(env):
    import dataclasses
    deps, src, tmp = env
    deps.api = SizedApi()
    src.behaviour = ["video", "video"]
    await run(deps, link())
    assert deps.api.buttons == []                       # normal mode: no button
    deps.settings = dataclasses.replace(deps.settings, big_files=True, whatsapp_bytes=64_000_000)
    deps.api = SizedApi()
    j = link("https://y/big"); j.id = "BIG001"
    await run(deps, j)
    (mid, rows), = deps.api.buttons
    assert mid == 77 and rows[0][0][1] == "wa:info"
    assert (await deps.db.cache_get("https://y/big"))[0][0]["size"] == 100_000_000   # kept for re-sends


async def test_per_video_blur_puts_a_button_under_the_download(env):
    from pochi.bot.blur import BlurOffers
    from pochi.bot.prefs import DEFAULTS
    deps, src, tmp = env

    class P:
        async def spoiler_mode(self, uid):
            return "ask"

        async def get(self, uid, key):
            return DEFAULTS[key]
    deps.prefs = P()
    deps.api = SizedApi()
    deps.blur = BlurOffers(deps.api)
    src.behaviour = ["video"]
    await run(deps, link())
    (mid, rows), = deps.api.buttons
    assert mid == 77 and rows[0][0][0] == "🕵️‍♀️ Blur" and rows[0][0][1].startswith("blur:")


async def test_every_button_goes_through_the_board_with_its_lifetime(env):
    """🔘 Share 30 s, 📱 stays, 🕵️‍♀️ a minute: all in one put on the saved board (survives /update)."""
    import dataclasses
    from pochi.bot.blur import BlurOffers
    from pochi.bot.prefs import DEFAULTS
    deps, src, tmp = env

    class P:
        async def spoiler_mode(self, uid):
            return "ask"

        async def get(self, uid, key):
            return DEFAULTS[key]

    class Share:
        async def offer(self, *a):
            return [[("📢 Share", "share:t")]]

    class Board:
        puts = []

        async def put(self, chat_id, message_id, *groups):
            self.puts.append((chat_id, message_id, [(g["rows"][0][0][0] if g["rows"] else None, g["for"])
                                                    for g in groups]))
    deps.prefs, deps.sharing, deps.buttons = P(), Share(), Board()
    deps.settings = dataclasses.replace(deps.settings, big_files=True, whatsapp_bytes=1)
    deps.api = SizedApi()
    deps.blur = BlurOffers(deps.api)
    src.behaviour = ["video"]
    await run(deps, link())
    (chat, mid, groups), = deps.buttons.puts
    assert (chat, mid) == (5, 77)
    shown = [g for g in groups if g[0]]
    assert shown == [("📢 Share", 30), ("📱 WhatsApp?", None), ("🕵️‍♀️ Blur", 60)]


async def test_subtitle_jobs_go_in_the_slow_line(env):
    """💬 Burning subtitles takes a while: it never holds up friends' links."""
    deps, src, tmp = env
    p = Pipeline(deps)
    await deps.queue.enqueue(Job(id="SUB001", user_id=5, chat_id=5, message_id=1, kind="subs",
                                 payload={"file_id": "V", "subs_file_id": "S", "subs_ext": ".srt", "offset": 0},
                                 site="local"))
    assert await deps.queue.claim_next(p.ready_for("main")) is None
    assert (await deps.queue.claim_next(p.ready_for("torrent"))).id == "SUB001"


async def test_found_subtitles_come_in_the_job_itself(env, monkeypatch):
    """💬 Find subtitles: the text from OpenSubtitles rides in the job, no file to download."""
    import pochi.core.pipeline as pl
    deps, src, tmp = env
    seen = {}

    async def fake_burn(ctx, video, subs, offset=0.0):
        seen["text"] = subs.read_text()
        out = video.with_name("out.mp4")
        out.write_bytes(b"v")
        return MediaItem(out, "video")
    monkeypatch.setattr(pl, "burn", fake_burn)

    async def download_file(file_id, dest):
        dest.write_bytes(b"video")
        return dest
    deps.api.download_file = download_file
    job = Job(id="SUB002", user_id=5, chat_id=5, message_id=1, kind="subs", site="local",
              payload={"file_id": "V", "subs_text": "1\n00:00:01,000 --> 00:00:02,000\nHola\n", "subs_ext": ".srt"})
    await deps.queue.enqueue(job)
    p = Pipeline(deps)
    claimed = await deps.queue.claim_next(p.ready_for("torrent"))
    await p.run(claimed)
    assert "Hola" in seen["text"]


async def test_the_burned_video_keeps_its_caption_and_says_which_subs(env, monkeypatch):
    """The movie's own caption comes back, plus · 📜 EN (no need to say "burned in": you can see them)."""
    import pochi.core.pipeline as pl
    deps, src, tmp = env

    async def fake_burn(ctx, video, subs, offset=0.0):
        out = video.with_name("out.mp4")
        out.write_bytes(b"v")
        return MediaItem(out, "video")
    monkeypatch.setattr(pl, "burn", fake_burn)

    async def download_file(file_id, dest):
        dest.write_bytes(b"video")
        return dest
    deps.api.download_file = download_file
    job = Job(id="SUB004", user_id=5, chat_id=5, message_id=1, kind="subs", site="local",
              payload={"file_id": "V", "subs_text": "1\n00:00:01,000 --> 00:00:02,000\nHi\n", "subs_ext": ".srt",
                       "lang": "en", "base_caption": "🏴‍☠️ <b>The Christmas Movie</b>"})
    await deps.queue.enqueue(job)
    p = Pipeline(deps)
    await p.run(await deps.queue.claim_next(p.ready_for("torrent")))
    assert deps.api.captions[-1] == "🏴‍☠️ <b>The Christmas Movie</b> · 📜 EN"


async def test_attached_subtitles_skip_the_video_and_send_just_the_file(env, monkeypatch):
    """📎 As a file: instant, nothing to re-make, the video isn't even downloaded."""
    deps, src, tmp = env

    async def no_download(file_id, dest):
        raise AssertionError("the video isn't needed")
    deps.api.download_file = no_download
    job = Job(id="SUB003", user_id=5, chat_id=5, message_id=1, kind="subs", site="local",
              payload={"file_id": "V", "subs_text": "1\n00:00:01,000 --> 00:00:02,000\nHola\n", "subs_ext": ".srt",
                       "sub_style": "attach", "video_name": "John Wick 2014", "lang": "es"})
    await deps.queue.enqueue(job)
    p = Pipeline(deps)
    await p.run(await deps.queue.claim_next(p.ready_for("torrent")))
    assert deps.api.sent == ["John Wick 2014.es.srt"]
    assert deps.api.captions[-1] == "📜 ES"


async def test_slow_line_jobs_get_far_longer_than_5_minutes(env, monkeypatch):
    """🏴‍☠️💬 Torrents and burning subtitles take a long time: they get their own, much longer limit."""
    import pochi.core.pipeline as pl
    deps, src, tmp = env
    import dataclasses
    deps.settings = dataclasses.replace(deps.settings, timeout_job_s=0.3, timeout_slow_job_s=5)

    async def slow_burn(ctx, video, subs, offset=0.0):
        await asyncio.sleep(0.8)                                     # longer than a normal job may take
        out = video.with_name("out.mp4")
        out.write_bytes(b"v")
        return MediaItem(out, "video")
    monkeypatch.setattr(pl, "burn", slow_burn)

    async def download_file(file_id, dest):
        dest.write_bytes(b"video")
        return dest
    deps.api.download_file = download_file
    job = Job(id="SUB009", user_id=5, chat_id=5, message_id=1, kind="subs", site="local",
              payload={"file_id": "V", "subs_text": "1\n00:00:01,000 --> 00:00:02,000\nHi\n", "subs_ext": ".srt",
                       "sub_style": "burn"})
    await deps.queue.enqueue(job)
    p = Pipeline(deps)
    await p.run(await deps.queue.claim_next(p.ready_for("torrent")))
    assert (await deps.db.metrics_recent("local", 1))[0]["ok"] == 1


def test_the_slow_limit_is_hours():
    from pochi.config import Settings
    assert Settings.timeout_slow_job_s >= 3 * 3600


async def test_an_audio_job_from_the_button_keeps_the_caption(env, monkeypatch):
    """🎧 Just the audio: the MP3 arrives with the video's caption."""
    import pochi.core.pipeline as pl
    deps, src, tmp = env

    async def fake_audio(ctx, item):
        out = item.path.with_name("a.mp3")
        out.write_bytes(b"a")
        return MediaItem(out, "audio")
    monkeypatch.setattr(pl, "extract_audio", fake_audio)

    async def download_file(file_id, dest):
        dest.write_bytes(b"video")
        return dest
    deps.api.download_file = download_file
    job = Job(id="AUD001", user_id=5, chat_id=5, message_id=1, kind="audio", site="local",
              payload={"file_id": "V", "keep_message": True, "caption": "🎵 <b>@someone</b>"})
    await deps.queue.enqueue(job)
    p = Pipeline(deps)
    await p.run(await deps.queue.claim_next(p.ready_for("main")))
    assert deps.api.captions[-1] == "🎵 <b>@someone</b>"


async def test_a_torrents_heavy_video_work_never_blocks_other_downloads(env, monkeypatch):
    """🏴‍☠️ Re-making a 1080p episode can take an hour: it runs beside friends' links, not in front of them."""
    import pochi.core.pipeline as pl
    deps, src, tmp = env
    seen = {}

    class Torrentish:
        name = "torrent"

        def matches(self, url):
            return "seedr.cc" in url

        def normalize(self, url):
            return url

        async def fetch(self, url, workdir, ctx):
            workdir.mkdir(parents=True, exist_ok=True)
            f = workdir / "ep.mkv"
            f.write_bytes(b"v")
            return FetchResult([MediaItem(f, "video")], "🏴‍☠️ ep", "torrent")

    async def ready(ctx, item, **kw):
        seen["low"] = ctx.low_priority
        return item
    monkeypatch.setattr(pl, "make_telegram_ready", ready)
    monkeypatch.setattr(pl, "ensure_public", lambda *a, **k: asyncio.sleep(0))
    deps.router.sources.insert(0, Torrentish())
    p = Pipeline(deps)
    job = Job(id="TOR777", user_id=5, chat_id=5, message_id=1, kind="link",
              payload={"url": "https://www.seedr.cc/folder/7"}, site="torrent")
    await deps.queue.enqueue(job)
    async with p.heavy:                                     # a friend's video is being squeezed right now
        await asyncio.wait_for(p.run(await deps.queue.claim_next(p.ready_for("torrent"))), 3)
    assert seen["low"] is True


async def test_low_priority_ffmpeg_runs_nice(tmp_path):
    from helpers import make_ctx
    from pochi.processors.telegram_ready import run_ffmpeg

    class Runner:
        async def run(self, argv, **kw):
            self.argv = argv
            out.write_bytes(b"x")
            from pochi.engines.runner import RunResult
            return RunResult(0, "", "")
    out = tmp_path / "o.mp4"
    ctx = make_ctx(tmp_path, None, Runner())
    ctx.low_priority = True
    await run_ffmpeg(ctx, ["-i", "a"], out, 10, "remux")
    assert ctx.runner.argv[:3] == ["nice", "-n", "15"]
    ctx.low_priority = False
    await run_ffmpeg(ctx, ["-i", "a"], out, 10, "remux")
    assert ctx.runner.argv[0] == "ffmpeg"


async def test_the_slow_line_works_on_the_sd_card_not_in_ram(env):
    """🏴‍☠️🔥 A 1 GB movie plus its burned copy doesn't fit the RAM disk (it ran out at 80% once)."""
    deps, src, tmp = env
    src.behaviour = ["video"]
    await run(deps, link(site="torrent"))
    assert deps.settings.overflow_dir in src.calls[-1].parents
    await run(deps, Job(id="FAST01", user_id=5, chat_id=5, message_id=1, kind="link", payload={"url": "https://y/2"},
                        site="youtube"))
    assert deps.settings.ram_scratch in src.calls[-1].parents      # everyday links stay fast, in RAM


async def test_live_falls_back_to_ytdlp_when_streamlink_has_no_plugin(env, monkeypatch):
    """Cam sites and others streamlink doesn't know: plan B records them with yt-dlp + ffmpeg."""
    import subprocess
    import pochi.core.pipeline as pl
    from pochi.core.errors import Unsupported
    from pochi.engines.streamlink import LiveRecording
    deps, src, tmp = env
    seen = {}

    async def no_plugin(runner, url, workdir, seconds, stop=None):
        raise Unsupported("streamlink: no plugin")

    async def plan_b(runner, url, workdir, seconds, stop=None, check=None):
        seen.update(url=url, seconds=seconds, check=check is not None)
        out = workdir / "live.ts"
        subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "testsrc=size=160x120:rate=10:duration=2",
                        "-c:v", "libx264", "-f", "mpegts", str(out)], check=True)
        return LiveRecording(out, "somebody", None)
    monkeypatch.setattr(pl, "record_live", no_plugin)
    monkeypatch.setattr(pl, "record_live_ytdlp", plan_b)
    job = live_job(60); job.payload["url"] = "https://chaturbate.com/somebody/"
    await run(deps, job)
    assert seen == {"url": "https://chaturbate.com/somebody/", "seconds": 60, "check": True}
    assert deps.status.events[-1] == ("done",)


@pytest.mark.parametrize("url", ["https://es.chaturbate.com/somebody/", "https://stripchat.com/somebody",
                                 "https://bongacams.com/somebody", "https://www.cam4.com/somebody",
                                 "https://www.camsoda.com/somebody"])
async def test_cam_site_links_point_to_live(env, url):
    deps, src, tmp = env
    await run(deps, link(url, site="generic"))
    assert deps.status.events[-1] == ("failed", M.TRY_LIVE) and src.calls == []


async def test_live_tries_the_page_scan_when_both_tools_fail(env, monkeypatch):
    import subprocess
    import pochi.core.pipeline as pl
    from pochi.core.errors import ToolFailed, Unsupported
    from pochi.engines.streamlink import LiveRecording
    deps, src, tmp = env
    seen = []

    async def no_plugin(runner, url, workdir, seconds, stop=None):
        raise Unsupported("streamlink: no plugin")

    async def ytdlp_fails(runner, url, workdir, seconds, stop=None, check=None):
        raise ToolFailed("yt-dlp", "nope")

    async def scan(runner, http, url, workdir, seconds, stop=None, check=None):
        seen.append((url, check is not None))
        out = workdir / "live.ts"
        subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "testsrc=size=160x120:rate=10:duration=2",
                        "-c:v", "libx264", "-f", "mpegts", str(out)], check=True)
        return LiveRecording(out, None, None)
    monkeypatch.setattr(pl, "record_live", no_plugin)
    monkeypatch.setattr(pl, "record_live_ytdlp", ytdlp_fails)
    monkeypatch.setattr(pl, "record_from_page", scan)
    job = live_job(60); job.payload["url"] = "https://cams.example/room"
    await run(deps, job)
    assert seen == [("https://cams.example/room", True)] and deps.status.events[-1] == ("done",)


async def test_live_says_unsupported_when_nothing_finds_a_stream(env, monkeypatch):
    import pochi.core.pipeline as pl
    from pochi.core.errors import Unsupported
    deps, src, tmp = env

    async def no(*a, **k):
        raise Unsupported("no")

    async def nothing(*a, **k):
        return None
    monkeypatch.setattr(pl, "record_live", no)
    monkeypatch.setattr(pl, "record_live_ytdlp", no)
    monkeypatch.setattr(pl, "record_from_page", nothing)
    job = live_job(60); job.payload["url"] = "https://cams.example/room"
    await run(deps, job)
    assert deps.status.events[-1] == ("failed", M.UNSUPPORTED)


async def test_torrent_file_names_never_reach_the_log(env, caplog, monkeypatch):
    """🏴‍☠️ Torrent files keep their real names (the movie's title): the log only says what kinds of files."""
    import pochi.core.pipeline as pl
    deps, src, tmp = env

    class Torrentish:
        name = "torrent"

        def matches(self, url):
            return "seedr.cc" in url

        def normalize(self, url):
            return url

        async def fetch(self, url, workdir, ctx):
            workdir.mkdir(parents=True, exist_ok=True)
            v, s = workdir / "Secret.Movie.2026.1080p.mkv", workdir / "Secret.Movie.2026.1080p.en.srt"
            v.write_bytes(b"v")
            s.write_text("1\n00:00:01,000 --> 00:00:02,000\nhi\n")
            return FetchResult([MediaItem(v, "video"), MediaItem(s, "document")], "🏴‍☠️ ep", "torrent")

    async def ready(ctx, item, **kw):
        return item
    monkeypatch.setattr(pl, "make_telegram_ready", ready)
    monkeypatch.setattr(pl, "ensure_public", lambda *a, **k: asyncio.sleep(0))
    deps.router.sources.insert(0, Torrentish())
    job = Job(id="TOR778", user_id=5, chat_id=5, message_id=1, kind="link",
              payload={"url": "https://www.seedr.cc/folder/8"}, site="torrent")
    with caplog.at_level(logging.INFO):
        await run(deps, job)
    assert "Downloaded 2 files" in caplog.text and "1 video, 1 document" in caplog.text
    assert "Secret.Movie" not in caplog.text


async def test_a_job_can_carry_its_own_cache_key(env):
    """♻️ Torrents: remembered by the torrent + files + subtitle setting, not by the Seedr folder (new each time)."""
    deps, src, tmp = env
    first = link("https://y/1")
    first.payload["cache_key"] = "torrent:abc"
    await run(deps, first)
    assert await deps.db.cache_get("torrent:abc") is not None
    again = link("https://y/2")
    again.id, again.payload["cache_key"] = "DEF456", "torrent:abc"
    await run(deps, again)
    assert len(src.calls) == 1 and deps.api.cached == ["FID"]


async def test_tuck_it_in_the_caption_adds_the_source_but_the_cache_never_keeps_it(env):
    """🔗 The link goes, but the video's caption ends with a tappable source. Someone else sending the same
    link gets Telegram's copy without anybody's link in it."""
    from pochi.bot.prefs import Prefs
    deps, src, tmp = env
    deps.prefs = Prefs(deps.db)
    await deps.db.pref_set(5, "delete_link", "caption")
    await run(deps, link("https://y/1"))
    assert deps.api.captions[-1].startswith("cap\n") and 'href="https://y/1"' in deps.api.captions[-1]
    assert await deps.db.cache_get("https://y/1") == ([{"kind": "photo", "file_id": "FID"}], "cap")
    got = []

    async def cached_one(chat_id, f, caption):
        got.append(caption)
    deps.api.send_cached_one = cached_one
    again = link("https://y/1")
    again.id = "DEF456"
    await run(deps, again)
    assert 'href="https://y/1"' in got[-1]
    friend = Job(id="FRI001", user_id=6, chat_id=6, message_id=1, kind="link", payload={"url": "https://y/1"},
                 site="youtube")
    await run(deps, friend)
    assert got[-1] == "cap"                                        # 🧹 their default: nothing tucked in


async def test_an_album_gets_one_note_with_share_and_blur_side_by_side(env):
    """🔘 Albums can't carry buttons: one small note with both, on one line, gone after a minute."""
    from pochi.bot.blur import BlurOffers
    from pochi.bot.prefs import DEFAULTS
    deps, src, tmp = env

    class P:
        async def spoiler_mode(self, uid):
            return "ask"

        async def get(self, uid, key):
            return DEFAULTS[key]

    class Share:
        async def offer(self, *a):
            return [[(M.SHARE_BUTTON, "share:t")]]

        async def channel(self):
            return (-100, "Pochi Cloud")

    class Api(FakeApi):
        notes = []

        async def send_group(self, chat_id, items, caption):
            return [SentFile(i.kind, f"F{n}", message_id=70 + n) for n, i in enumerate(items)]

        async def send_text(self, chat_id, text, reply_to=None, buttons=None):
            self.notes.append((text, buttons))
            return 99
    deps.prefs, deps.sharing, deps.api = P(), Share(), Api()
    deps.blur = BlurOffers(deps.api)
    src.behaviour = ["album"]
    await run(deps, link())
    (text, buttons), = deps.api.notes
    assert "Pochi Cloud" in text and len(buttons) == 1
    assert [b[0] for b in buttons[0]] == [M.SHARE_BUTTON, "🕵️‍♀️ Blur"]


# --- 🟧 the Reddit line -----------------------------------------------------------------------------

def reddit_link(n=1):
    j = link(f"https://www.reddit.com/r/a/comments/{n}x/", site="reddit")
    j.id = f"RED{n:03d}"
    return j


async def test_reddit_links_wait_while_reddit_is_paused(env):
    """⏸️ During a Reddit pause the link isn't even tried: it waits in line (hours if need be)."""
    from pochi.guards.reddit import RedditLine
    deps, src, tmp = env
    deps.reddit_line = RedditLine(deps.sessions, deps.db, deps.clock)
    await deps.sessions.rest("reddit")
    await deps.queue.enqueue(reddit_link())
    p = Pipeline(deps)
    assert await deps.queue.claim_next(p.ready_for("main")) is None
    deps.clock.t += 31 * 60                                     # the pause is over
    assert (await deps.queue.claim_next(p.ready_for("main"))).id == "RED001"


async def test_a_reddit_block_mid_download_puts_the_link_back_in_line(env):
    """🟧 Reddit says 'too many requests' while she's on it: back in line with an arrival time, not a failure.
    After MAX_TRIES she gives up, with a plain message that never mentions the block."""
    from pochi.core.errors import SiteCoolingDown
    from pochi.guards.reddit import MAX_TRIES, RedditLine
    deps, src, tmp = env
    deps.reddit_line = RedditLine(deps.sessions, deps.db, deps.clock)
    src.behaviour = [SiteCoolingDown("reddit", deps.clock() + 1800, deps.clock())] * MAX_TRIES
    p = Pipeline(deps)
    await deps.queue.enqueue(reddit_link())
    for n in range(MAX_TRIES):
        deps.clock.t += 3 * 3600
        job = await deps.queue.claim_next(p.ready_for("main"))
        assert job is not None, n
        await p.run(job)
    waits = [e for e in deps.status.events if e[0] == "waiting"]
    failed = [e for e in deps.status.events if e[0] == "failed"]
    assert len(waits) == MAX_TRIES - 1 and len(failed) == 1
    assert "reddit" not in failed[0][1].lower() and "límite" not in failed[0][1].lower()
    assert failed[0][1] in M.pool("DOWNLOAD_FAILED")


async def test_each_reddit_download_starts_the_spacing(env):
    from pochi.guards.reddit import SPACING_S, RedditLine
    deps, src, tmp = env
    deps.reddit_line = RedditLine(deps.sessions, deps.db, deps.clock)
    await run(deps, reddit_link(1))
    await deps.queue.enqueue(reddit_link(2))
    p = Pipeline(deps)
    assert await deps.queue.claim_next(p.ready_for("main")) is None   # too soon after the first
    deps.clock.t += SPACING_S
    assert (await deps.queue.claim_next(p.ready_for("main"))).id == "RED002"


async def test_the_boss_hears_about_a_reddit_pause_once(env):
    """⚠️ Friends never see it; the boss gets one note per pause (not one per waiting link)."""
    from pochi.core.errors import SiteCoolingDown
    from pochi.guards.reddit import RedditLine
    deps, src, tmp = env
    deps.reddit_line = RedditLine(deps.sessions, deps.db, deps.clock)
    until = await deps.sessions.rest("reddit")
    src.behaviour = [SiteCoolingDown("reddit", until, deps.clock())] * 2
    p = Pipeline(deps)
    for n in (1, 2):
        await p.run(reddit_link(n))
    notes = [m for m in deps.notifier.msgs if "Reddit" in m]
    assert len(notes) == 1 and "⚠️" in notes[0]
