import re
import pytest

from helpers import settings
from pochi.bot.access import is_admin, is_allowed
from pochi.bot.parsing import media_target_error, parse_media_command
from pochi.bot.status import ChatStatusReporter, StatusSnapshot, format_status, queued_text, stage_text
from pochi.core.models import Job
from pochi.guards.instagram import IgStatus
from pochi.text import messages as M


def test_parse_media_command():
    assert parse_media_command("/trim@vid_bot 0:10-0:20") == ("trim", "0:10-0:20")
    assert parse_media_command("/convert") == ("convert", "")
    assert parse_media_command("/subs +2.5") == ("subs", "+2.5")
    assert parse_media_command("/TRIM exact 1-2") == ("trim", "exact 1-2")
    assert parse_media_command("hello") is None and parse_media_command(None) is None
    assert parse_media_command("/trimmer 1-2") is None


def test_media_target_error():
    assert media_target_error(True) is None
    from pochi.text import messages as M
    assert media_target_error(False) == M.NO_VIDEO_TO_EDIT


def test_queued_text():
    assert queued_text(2, None) == "ur #2 in line bestie, don't go anywhere 🥺👉👈"
    assert queued_text(2, 170).startswith("#2 in line~ insta is napping") and re.search(r"\d\d:\d\d", queued_text(2, 170))


def test_stage_text():
    from pochi.text import messages as M
    assert stage_text("downloading") in M.pool("DOWNLOADING") and stage_text("processing") in M.pool("PROCESSING")
    assert stage_text("sending") in M.pool("SENDING") and stage_text("compressing") in M.pool("COMPRESSING")


def snap(ig):
    return StatusSnapshot(queued=2, running=1, own_jobs=[("ABC123", "queued")], ig=ig, uptime_s=3700,
                          versions={"yt-dlp": "2026.11.01"}, tz_offset_s=0)


def test_format_status_cooling_and_admin_only_fields():
    import calendar
    until = calendar.timegm((2026, 11, 25, 14, 5, 0))
    user = format_status(snap(IgStatus("cooling", until, 3)), is_admin=False)
    assert "until 14:05" in user and "ABC123 · in line" in user and "awake" not in user
    admin = format_status(snap(IgStatus("ok", None, 3)), is_admin=True)
    assert "awake for 1h 1m" in admin and "yt-dlp 2026.11.01" in admin


def test_format_status_needs_cookies():
    assert "cookies" in format_status(snap(IgStatus("needs_cookies", None, 0)), is_admin=False)


def test_status_speaks_in_her_voice_and_the_concierges():
    """💅 /status sounds like Pochi (or the Concierge), not like a server log."""
    from pochi.text import messages as M
    cute = format_status(snap(IgStatus("ok", None, 3)), is_admin=False)
    assert cute == cute.lower().replace("abc123", "ABC123") and "2 waiting" in cute and "insta" in cute
    with M.speaking("normal"):
        formal = format_status(snap(IgStatus("ok", None, 3)), is_admin=False)
    assert formal.startswith("📋 Status") and "Your requests" in formal and "ABC123 · waiting" in formal


def test_access():
    s = settings(allowed_user_ids="7")
    assert is_allowed(7, s) and is_allowed(1, s) and not is_allowed(99, s)
    assert is_admin(1, s) and not is_admin(7, s)


class Api:
    def __init__(self):
        self.calls = []

    async def edit_text(self, chat_id, message_id, text):
        self.calls.append(("edit", message_id, text))

    async def delete(self, chat_id, message_id):
        self.calls.append(("delete", message_id))

    async def send_text(self, chat_id, text, reply_to=None):
        self.calls.append(("send", text, reply_to))
        return 1

    async def send_chat_action(self, chat_id, action):
        pass


@pytest.mark.anyio
async def test_status_reporter_edits_then_deletes_or_replaces():
    api = Api()
    r = ChatStatusReporter(api)
    j = Job(id="A", user_id=1, chat_id=1, message_id=9, kind="link", payload={}, site="y", status_message_id=50)
    await r.stage(j, "downloading")
    await r.done(j)
    j2 = Job(id="B", user_id=1, chat_id=1, message_id=9, kind="link", payload={}, site="y", status_message_id=51)
    await r.failed(j2, "nope")
    j3 = Job(id="C", user_id=1, chat_id=1, message_id=9, kind="link", payload={}, site="y")
    await r.failed(j3, "nope")
    assert api.calls == [("edit", 50, stage_text("downloading", seed=j.id)), ("delete", 50), ("edit", 51, "❌ nope"),
                         ("send", "❌ nope", 9)]


class ActionApi(Api):
    def __init__(self):
        super().__init__()
        self.actions = []

    async def send_chat_action(self, chat_id, action):
        self.actions.append(action)


@pytest.mark.anyio
async def test_presence_shows_chat_actions_and_keeps_them_alive():
    import asyncio
    api = ActionApi()
    r = ChatStatusReporter(api, action_interval=0.05, busy=False)
    j = Job(id="P", user_id=1, chat_id=1, message_id=9, kind="link", payload={}, site="y", status_message_id=5)
    await r.stage(j, "downloading")
    await asyncio.sleep(0.18)
    assert api.actions.count("record_video") >= 3               # refreshed, not sent once
    await r.stage(j, "sending")
    await asyncio.sleep(0.08)
    assert api.actions[-1] == "upload_video"
    await r.done(j)
    n = len(api.actions)
    await asyncio.sleep(0.12)
    assert len(api.actions) == n                                 # stops when the job ends


@pytest.mark.anyio
async def test_presence_stops_on_failure_and_on_stop():
    import asyncio
    api = ActionApi()
    r = ChatStatusReporter(api, action_interval=0.05)
    j = Job(id="Q", user_id=1, chat_id=1, message_id=9, kind="link", payload={}, site="y", status_message_id=5)
    await r.stage(j, "processing")
    await r.failed(j, "nope")
    n = len(api.actions)
    await asyncio.sleep(0.12)
    assert len(api.actions) == n
    await r.stage(j, "compressing")
    await r.stop(j)
    n = len(api.actions)
    await asyncio.sleep(0.12)
    assert len(api.actions) == n


@pytest.mark.anyio
async def test_presence_survives_api_errors():
    import asyncio

    class Flaky(ActionApi):
        async def send_chat_action(self, chat_id, action):
            self.actions.append(action)
            raise RuntimeError("network")
    api = Flaky()
    r = ChatStatusReporter(api, action_interval=0.05)
    j = Job(id="R", user_id=1, chat_id=1, message_id=9, kind="link", payload={}, site="y", status_message_id=5)
    await r.stage(j, "downloading")
    await asyncio.sleep(0.15)
    await r.done(j)
    assert len(api.actions) >= 2


class Dice:
    """A predictable stand-in for random: a fun status every 3 refreshes, always the first one on the list."""
    def randint(self, a, b):
        return 3

    def choice(self, seq):
        return seq[0]


@pytest.mark.anyio
async def test_busy_pochi_slips_in_a_random_status_now_and_then():
    """🐝 She looks like she's juggling: every few refreshes a different status, then back to the real one."""
    import asyncio
    from pochi.bot.status import BUSY_ACTIONS
    api = ActionApi()
    r = ChatStatusReporter(api, action_interval=0.01, rng=Dice())
    j = Job(id="S", user_id=1, chat_id=1, message_id=9, kind="link", payload={}, site="y", status_message_id=5)
    await r.stage(j, "downloading")
    await asyncio.sleep(0.15)
    await r.done(j)
    a = api.actions
    fun = [i for i, x in enumerate(a) if x != "record_video"]
    assert fun and all(a[i] in BUSY_ACTIONS for i in fun)
    assert all(a[i + 1] == "record_video" for i in fun if i + 1 < len(a))   # straight back to work
    assert a[0] == "record_video"                                             # starts with the truth


@pytest.mark.anyio
async def test_sending_is_never_shuffled():
    """The last bit stays honest: "sending a photo…" means it's about to land."""
    import asyncio
    api = ActionApi()
    r = ChatStatusReporter(api, action_interval=0.01, rng=Dice())
    j = Job(id="T", user_id=1, chat_id=1, message_id=9, kind="link", payload={}, site="y", status_message_id=5)
    await r.stage(j, "sending_photo")
    await asyncio.sleep(0.12)
    await r.done(j)
    assert set(api.actions) == {"upload_photo"}


@pytest.mark.parametrize("kinds,stage", [
    ({"photo"}, "sending_photo"), ({"photo", "audio"}, "sending_photo"),      # a slideshow with its music
    ({"audio"}, "sending_audio"), ({"document"}, "sending_document"),
    ({"video"}, "sending"), ({"video", "photo"}, "sending"), ({"animation"}, "sending"), (set(), "sending")])
def test_the_sending_status_matches_what_is_sent(kinds, stage):
    from pochi.bot.status import sending_stage
    assert sending_stage(kinds) == stage


def test_command_name_is_read_from_the_text():
    from pochi.bot.parsing import command_name
    assert command_name("/stats") == "stats"
    assert command_name("/Stats@PochiBot extra words") == "stats"
    assert command_name("hello /stats") is None
    assert command_name("https://x.com/a") is None and command_name(None) is None


def test_unknown_command_reply_names_the_command():
    from pochi.text import messages as M
    for persona in ("pochi", "normal"):
        with M.speaking(persona):
            text = M.UNKNOWN_COMMAND.format(cmd="/stats")
        assert "/stats" in text and "/help" in text


def test_audio_is_a_media_command():
    from pochi.bot.parsing import parse_media_command
    assert parse_media_command("/audio https://youtu.be/x") == ("audio", "https://youtu.be/x")
    assert parse_media_command("/Audio") == ("audio", "")


def test_what_audio_uses():
    from pochi.bot.parsing import audio_source
    assert audio_source(["https://a"], own_video=True, reply_video=True, reply_urls=["https://b"]) == "links"
    assert audio_source([], own_video=True, reply_video=True, reply_urls=[]) == "own_video"
    assert audio_source([], own_video=False, reply_video=True, reply_urls=["https://b"]) == "reply_video"
    assert audio_source([], own_video=False, reply_video=False, reply_urls=["https://b"]) == "reply_links"
    assert audio_source([], own_video=False, reply_video=False, reply_urls=[]) is None


@pytest.mark.parametrize("args,expected", [
    ("https://twitch.tv/x", ("https://twitch.tv/x", 210)),
    ("https://twitch.tv/x 1:00", ("https://twitch.tv/x", 60)),
    ("https://twitch.tv/x 45", ("https://twitch.tv/x", 45)),
    ("https://twitch.tv/x 9:00", ("https://twitch.tv/x", 210)),     # capped at 3:30
    ("2:00 https://twitch.tv/x", ("https://twitch.tv/x", 120)),
])
def test_live_args(args, expected):
    from pochi.bot.parsing import parse_live
    assert parse_live(args) == expected


@pytest.mark.parametrize("args", ["", "1:00", "https://twitch.tv/x 0:02", "https://twitch.tv/x abc"])
def test_live_args_errors(args):
    from pochi.bot.parsing import parse_live
    from pochi.text import messages as M
    with pytest.raises(ValueError) as e:
        parse_live(args)
    assert "/live" in str(e.value) and "3:30" in str(e.value) and "{" not in str(e.value)


def test_chat_states_change_with_what_pochi_is_doing():
    from pochi.bot.status import action_for
    from pochi.core.models import Job
    link = Job(id="A", user_id=1, chat_id=1, message_id=1, kind="link", payload={"url": "u"}, site="x")
    audio_link = Job(id="B", user_id=1, chat_id=1, message_id=1, kind="link", payload={"url": "u", "audio": True},
                     site="x")
    audio_cmd = Job(id="C", user_id=1, chat_id=1, message_id=1, kind="audio", payload={}, site="local")
    live = Job(id="D", user_id=1, chat_id=1, message_id=1, kind="live", payload={}, site="live")
    assert action_for("checking", link) == "typing"
    assert action_for("downloading", link) == "record_video"
    assert action_for("downloading", audio_link) == "record_voice"
    assert action_for("processing", audio_cmd) == "record_voice"
    assert action_for("recording", live) == "record_video_note"
    assert action_for("compressing", link) == "choose_sticker"
    assert action_for("sending", link) == "upload_video"
    assert action_for("sending_photo", link) == "upload_photo"
    assert action_for("sending_audio", audio_link) == "upload_voice"
    assert action_for("sending_document", link) == "upload_document"


def test_every_sending_step_has_text():
    from pochi.bot.status import stage_text
    from pochi.text import messages as M
    for s in ("sending_photo", "sending_audio", "sending_document", "checking"):
        assert stage_text(s) in M.pool("SENDING") or stage_text(s) in M.pool("WORKING")


@pytest.mark.parametrize("args,expected", [
    ("vimeo.com 🟦 Vimeo", ("vimeo.com", "🟦", "Vimeo")),
    ("https://www.Example.TV/watch 🎬 Example TV", ("example.tv", "🎬", "Example TV")),
    ("vimeo.com off", ("vimeo.com", None, None)),
])
def test_label_command(args, expected):
    from pochi.bot.parsing import parse_label
    assert parse_label(args) == expected


@pytest.mark.parametrize("args", ["", "vimeo.com", "vimeo.com 🟦", "notadomain 🟦 X"])
def test_label_command_errors(args):
    from pochi.bot.parsing import LABEL_USAGE, parse_label
    with pytest.raises(ValueError) as e:
        parse_label(args)
    assert str(e.value) == LABEL_USAGE


@pytest.mark.anyio
async def test_a_status_message_that_is_gone_stops_being_edited():
    """Someone deleted it (or it got tidied): log once, stop editing, keep the job going."""
    from pochi.delivery.telegram import PermanentSendError

    class GoneApi(ActionApi):
        def __init__(self):
            super().__init__()
            self.edits = 0

        async def edit_text(self, *a, **k):
            self.edits += 1
            raise PermanentSendError("Telegram server says - Bad Request: message to edit not found")
    api = GoneApi()
    r = ChatStatusReporter(api, action_interval=10, busy=False)
    j = Job(id="G", user_id=1, chat_id=1, message_id=9, kind="subs", payload={}, site="local", status_message_id=5)
    await r.progress(j, "processing", 10)       # no error out of here
    await r.progress(j, "processing", 20)
    await r.stage(j, "sending")
    assert api.edits == 1 and j.status_message_id is None
    await r.done(j)


class EditApi(ActionApi):
    def __init__(self):
        super().__init__()
        self.texts = []

    async def edit_text(self, chat_id, message_id, text, **k):
        self.texts.append(text)


@pytest.mark.anyio
@pytest.mark.parametrize("persona", ["pochi", "normal"])
async def test_the_person_sees_how_long_is_left(persona):
    """⏳ Under the bar: about how long is left, worked out from how fast it's going so far."""
    from pochi.text import messages as M
    api, now = EditApi(), {"t": 0.0}
    r = ChatStatusReporter(api, action_interval=10, busy=False, clock=lambda: now["t"])
    j = Job(id="E", user_id=1, chat_id=1, message_id=9, kind="subs", payload={}, site="local", status_message_id=5)
    with M.speaking(persona):
        await r.progress(j, "processing", 10)
        assert "⏳" not in api.texts[-1]                   # too early to tell
        now["t"] = 600
        await r.progress(j, "processing", 30)             # 20% in 10 min -> 70% left = 35 min
        assert "35 min" in api.texts[-1]
        now["t"] = 610
        await r.progress(j, "processing", 30.2)
        now["t"] = 900
        await r.progress(j, "processing", 32)
        assert "⏳ about" in api.texts[-1]
    await r.done(j)


def test_time_left_reads_nicely():
    from pochi.bot.status import time_left
    assert time_left(90) == "about 2 min"
    assert time_left(30) == "about 1 min"
    assert time_left(3600 + 20 * 60) == "about 1 h 20 min"
    assert time_left(2 * 3600) == "about 2 h"


@pytest.mark.anyio
async def test_the_moment_line_stays_on_top_the_whole_time():
    """💕 '4chan?? ew…' used to vanish the second the download started. It stays above every step now."""
    api, now = EditApi(), {"t": 0.0}
    r = ChatStatusReporter(api, action_interval=10, busy=False, clock=lambda: now["t"])
    j = Job(id="M", user_id=1, chat_id=1, message_id=9, kind="link", site="generic", status_message_id=5,
            payload={"url": "https://boards.4chan.org/g/1", "moment": "4chan?? ew… i'm wearing gloves 🫪"})
    await r.stage(j, "downloading")
    await r.progress(j, "downloading", 40)
    await r.stage(j, "sending")
    assert len(api.texts) == 3 and all(t.startswith("4chan?? ew… i'm wearing gloves 🫪\n") for t in api.texts)
    j.payload.pop("moment")
    await r.stage(j, "sending")
    assert not api.texts[-1].startswith("4chan")                    # most jobs: no extra line
    await r.done(j)


def test_live_takes_a_link_without_https():
    """🔴 Telegram shows 'www.tiktok.com/@someone/live' without https://: Pochi must still see the link."""
    from pochi.bot.parsing import parse_live
    assert parse_live("www.tiktok.com/@someone/live")[0] == "https://www.tiktok.com/@someone/live"
    assert parse_live("tiktok.com/@someone/live 1:00") == ("https://tiktok.com/@someone/live", 60)
    assert parse_live("twitch.tv/someone")[0] == "https://twitch.tv/someone"
    with pytest.raises(ValueError):
        parse_live("hola 1:00")                                  # still no link: the how-to


def test_format_status_shows_the_paused_instagram_account():
    s = snap(IgStatus("ok", None, 3))
    s.ig_paused = "auto"
    text = format_status(s, is_admin=True)
    assert "⏸️" in text


def test_format_status_tells_the_boss_about_cookieless_tries():
    s = snap(IgStatus("needs_cookies", None, 0))
    text = format_status(s, is_admin=True)
    assert M.STATUS_IG_STRANGER_ON in text
    s.ig_stranger_until = 2_000_000_000.0
    text = format_status(s, is_admin=True)
    assert "🔓" in text and M.STATUS_IG_STRANGER_ON not in text
    assert M.STATUS_IG_STRANGER_ON not in format_status(snap(IgStatus("needs_cookies", None, 0)), is_admin=False)
