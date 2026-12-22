import pytest

from pochi.text import messages as M
from pochi.core.models import FetchResult, MediaItem
from pochi.delivery.telegram import (PermanentSendError, SentFile, TransientSendError, deliver,
                                        deliver_cached, plan_cached, plan_sends, with_retries)


def item(tmp_path, name, kind, size=10):
    p = tmp_path / name
    with open(p, "wb") as f:
        f.truncate(size)
    return MediaItem(p, kind)


def test_plan_23_photos_three_albums(tmp_path):
    steps = plan_sends([item(tmp_path, f"{i}.jpg", "photo") for i in range(23)], "cap")
    assert [len(s.items) for s in steps] == [10, 10, 3]
    assert [s.kind for s in steps] == ["group"] * 3
    assert steps[0].caption == "cap" and steps[1].caption is None


def test_plan_big_photo_and_gif_sent_alone(tmp_path):
    v = item(tmp_path, "a.mp4", "video")
    big = item(tmp_path, "b.jpg", "photo", 11 * 1024 * 1024)
    gif = item(tmp_path, "c.gif", "animation")
    steps = plan_sends([v, big, gif], "cap")
    assert [(s.kind, [i.path.name for i in s.items], s.caption, s.as_document) for s in steps] == [
        ("one", ["a.mp4"], "cap", False), ("one", ["b.jpg"], None, True), ("one", ["c.gif"], None, False)]


def test_single_item_is_one_step(tmp_path):
    steps = plan_sends([item(tmp_path, "a.mp4", "video")], "cap")
    assert len(steps) == 1 and steps[0].kind == "one"


def test_plan_cached_groups():
    files = [SentFile("photo", str(i)) for i in range(12)] + [SentFile("animation", "g"), SentFile("document", "d")]
    steps = plan_cached(files, "cap")
    assert [(s.kind, len(s.items)) for s in steps] == [("group", 10), ("group", 2), ("one", 1), ("one", 1)]
    assert steps[0].caption == "cap"


@pytest.mark.anyio
async def test_retry_honours_retry_after():
    sleeps, n = [], {"c": 0}

    async def fn():
        n["c"] += 1
        if n["c"] == 1:
            raise TransientSendError(retry_after=7)
        return "ok"

    async def fake_sleep(s):
        sleeps.append(s)
    assert await with_retries(fn, sleep=fake_sleep) == "ok" and sleeps == [7]


@pytest.mark.anyio
async def test_permanent_error_not_retried():
    n = {"c": 0}

    async def fn():
        n["c"] += 1
        raise PermanentSendError("bad")
    with pytest.raises(PermanentSendError):
        await with_retries(fn, sleep=None)
    assert n["c"] == 1


@pytest.mark.anyio
async def test_gives_up_after_three():
    sleeps = []

    async def fn():
        raise TransientSendError(None)

    async def fake_sleep(s):
        sleeps.append(s)
    with pytest.raises(TransientSendError):
        await with_retries(fn, sleep=fake_sleep)
    assert sleeps == [2, 4]


class FakeApi:
    def __init__(self):
        self.sent = []

    async def send_group(self, chat_id, items, caption):
        self.sent.append(("group", [i.path.name for i in items], caption))
        return [SentFile(i.kind, f"F{i.path.name}") for i in items]

    async def send_one(self, chat_id, item, caption, as_document=False):
        self.sent.append(("one", [item.path.name], caption))
        return SentFile("document" if as_document else item.kind, f"F{item.path.name}")


@pytest.mark.anyio
async def test_deliver_returns_file_ids_in_order(tmp_path):
    api = FakeApi()
    r = FetchResult([item(tmp_path, "a.jpg", "photo"), item(tmp_path, "b.mp4", "video")], "cap", "x")
    files = await deliver(api, 1, r)
    assert [f.file_id for f in files] == ["Fa.jpg", "Fb.mp4"] and api.sent[0][2] == "cap"


class RefusingApi(FakeApi):
    """Telegram refuses photos sent as photos (e.g. PHOTO_INVALID_DIMENSIONS), but accepts files."""

    def __init__(self, refuse_groups=True):
        super().__init__()
        self.refuse_groups = refuse_groups

    async def send_group(self, chat_id, items, caption):
        if self.refuse_groups and any(i.kind == "photo" for i in items):
            raise PermanentSendError("Bad Request: PHOTO_INVALID_DIMENSIONS")
        return await super().send_group(chat_id, items, caption)

    async def send_one(self, chat_id, item, caption, as_document=False):
        if item.kind == "photo" and not as_document:
            raise PermanentSendError("Bad Request: PHOTO_INVALID_DIMENSIONS")
        self.sent.append(("doc" if as_document else "one", [item.path.name], caption))
        return SentFile("document" if as_document else item.kind, f"F{item.path.name}")


@pytest.mark.anyio
async def test_refused_photo_is_sent_as_a_file(tmp_path):
    api = RefusingApi()
    files = await deliver(api, 1, FetchResult([item(tmp_path, "big.jpeg", "photo")], "cap", "reddit"))
    assert api.sent == [("doc", ["big.jpeg"], "cap")] and files[0].kind == "document"


@pytest.mark.anyio
async def test_refused_album_is_sent_one_by_one_keeping_the_caption_first(tmp_path):
    api = RefusingApi()
    items = [item(tmp_path, "a.jpg", "photo"), item(tmp_path, "b.mp4", "video")]
    files = await deliver(api, 1, FetchResult(items, "cap", "reddit"))
    assert api.sent == [("doc", ["a.jpg"], "cap"), ("one", ["b.mp4"], None)]
    assert [f.kind for f in files] == ["document", "video"]


@pytest.mark.anyio
async def test_other_refusals_become_a_normal_message(tmp_path):
    from pochi.core.errors import TelegramRefused

    class Api(FakeApi):
        async def send_one(self, chat_id, item, caption, as_document=False):
            raise PermanentSendError("Bad Request: VIDEO_FILE_INVALID")
    with pytest.raises(TelegramRefused) as e:
        await deliver(Api(), 1, FetchResult([item(tmp_path, "v.mp4", "video")], "cap", "x"))
    assert e.value.user_message == M.TELEGRAM_REFUSED and "VIDEO_FILE_INVALID" in e.value.log_detail


def test_spoiler_only_on_photos_videos_and_gifs():
    from pochi.delivery.telegram import spoiler_kwargs, spoiler_var
    assert spoiler_kwargs("video") == {}
    token = spoiler_var.set(True)
    try:
        assert all(spoiler_kwargs(k) == {"has_spoiler": True} for k in ("photo", "video", "animation"))
        assert spoiler_kwargs("document") == {} and spoiler_kwargs("audio") == {}
    finally:
        spoiler_var.reset(token)


@pytest.mark.anyio
async def test_cached_resends_know_where_each_file_landed():
    """🕵️‍♀️ Blur, 🎧 audio and 📢 share need each file's new message: cached re-sends must fill it in too."""
    class Api:
        n = 100

        async def send_cached_one(self, chat_id, file, caption):
            self.n += 1
            return [self.n]

        async def send_cached_group(self, chat_id, files, caption):
            ids = list(range(self.n + 1, self.n + 1 + len(files)))
            self.n += len(files)
            return ids

    one = [SentFile("video", "A")]
    assert await deliver_cached(Api(), 1, one, "cap") == [101] and one[0].message_id == 101
    album = [SentFile("photo", f"P{i}") for i in range(3)]
    ids = await deliver_cached(Api(), 1, album, "cap")
    assert [f.message_id for f in album] == ids == [101, 102, 103]
