"""📲 Inline mode: in any chat, "@pochi <link>" → pick a result → a placeholder that shows her progress, then
turns into the video. The download itself runs like any other job, in the person's own Pochi chat (Telegram
only lets a bot put a file into an inline message once it's already on Telegram)."""
import pytest

from pochi.bot.inline import InlinePicks, find_link, inline_job
from pochi.bot.status import ChatStatusReporter, stage_text
from pochi.core.models import Job

pytestmark = pytest.mark.anyio


# ---- remembering what was offered --------------------------------------------------------------

def test_a_pick_is_remembered_for_its_own_person_only():
    now = [1000.0]
    picks = InlinePicks(clock=lambda: now[0])
    tok = picks.add(5, "https://vm.tiktok.com/x", audio=False)
    assert len(f"v:{tok}") <= 64                             # Telegram's limit for result ids
    assert picks.take(tok, 6) is None                       # someone else can't claim it
    assert picks.take(tok, 5) == ("https://vm.tiktok.com/x", False)
    assert picks.take(tok, 5) is None                       # used once


def test_old_picks_are_forgotten():
    now = [1000.0]
    picks = InlinePicks(clock=lambda: now[0])
    tok = picks.add(5, "https://x/1", audio=True)
    now[0] += 16 * 60
    assert picks.take(tok, 5) is None


def test_the_store_stays_small():
    picks = InlinePicks()
    for i in range(1000):
        picks.add(5, f"https://x/{i}", audio=False)
    assert len(picks) <= InlinePicks.MAX


def test_the_link_comes_from_what_they_typed():
    assert find_link("https://vm.tiktok.com/ZM123/ lol") == "https://vm.tiktok.com/ZM123/"
    assert find_link("check vm.tiktok.com/ZM123") == "https://vm.tiktok.com/ZM123"
    assert find_link("hello") is None
    assert find_link("") is None


def test_an_inline_job_runs_in_their_own_chat():
    job = inline_job(7, "https://x/1", "IMID", audio=True, site="youtube")
    assert job.chat_id == 7 and job.user_id == 7 and job.payload == {"url": "https://x/1", "audio": True,
                                                                     "inline": "IMID"}
    assert job.status_message_id is None and job.kind == "link"


# ---- the placeholder in the group shows her progress --------------------------------------------

class Api:
    def __init__(self):
        self.calls = []

    async def edit_text(self, chat_id, message_id, text, **kw):
        self.calls.append(("edit", message_id, text))

    async def edit_inline_text(self, inline_id, text):
        self.calls.append(("inline", inline_id, text))

    async def delete(self, chat_id, message_id):
        self.calls.append(("delete", message_id))

    async def send_text(self, chat_id, text, reply_to=None):
        self.calls.append(("send", text))
        return 1

    async def send_chat_action(self, chat_id, action):
        self.calls.append(("action", action))


def ijob():
    return Job(id="IN1", user_id=7, chat_id=7, message_id=0, kind="link",
               payload={"url": "https://x/1", "inline": "IMID"}, site="tiktok")


async def test_progress_shows_in_the_group_message_not_their_chat():
    api = Api()
    r = ChatStatusReporter(api)
    j = ijob()
    await r.stage(j, "downloading")
    await r.progress(j, "compressing", 42)
    await r.done(j)
    assert api.calls[0] == ("inline", "IMID", stage_text("downloading", seed=j.id))
    assert api.calls[1][0] == "inline" and "42%" in api.calls[1][2]
    assert not [c for c in api.calls if c[0] in ("action", "send", "edit", "delete")]   # nothing in their chat


async def test_a_failure_shows_in_the_group_message():
    api = Api()
    await ChatStatusReporter(api).failed(ijob(), "it's gone")
    assert api.calls == [("inline", "IMID", "❌ it's gone")]


# ---- delivery: the placeholder becomes the video -------------------------------------------------

async def test_delivery_puts_the_first_file_into_the_group_message(tmp_path):
    from pochi.bot.inline import finish_inline
    from pochi.delivery.telegram import SentFile
    seen = []

    class MediaApi:
        async def edit_inline_media(self, inline_id, kind, file_id, caption):
            seen.append((inline_id, kind, file_id, caption))
    await finish_inline(MediaApi(), ijob(), [SentFile("video", "F1"), SentFile("photo", "F2")], "🎵 TikTok")
    (imid, kind, fid, cap), = seen
    assert (imid, kind, fid) == ("IMID", "video", "F1")
    assert cap.startswith("🎵 TikTok") and "+1" in cap          # the rest are in their Pochi chat
    seen.clear()
    await finish_inline(MediaApi(), ijob(), [SentFile("video", "F1")], "🎵 TikTok")
    assert seen[0][3] == "🎵 TikTok"


def test_the_placeholder_button_carries_its_pick():
    """If Telegram never says which result was picked (inline feedback off), tapping ⏳ starts it instead."""
    from pochi.bot.inline import button_data, parse_button
    data = button_data("v", "AbC_123-xyz")
    assert len(data.encode()) <= 64 and parse_button(data) == ("v", "AbC_123-xyz")
    assert parse_button("inline:wait") is None and parse_button("pref:x") is None
