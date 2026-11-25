import pytest

from vid_down.core.models import FetchResult, MediaItem
from vid_down.delivery.telegram import (PermanentSendError, SentFile, TransientSendError, deliver,
                                        plan_cached, plan_sends, with_retries)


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
