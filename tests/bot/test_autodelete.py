import asyncio

import pytest

from vid_down.bot.autodelete import delete_later

pytestmark = pytest.mark.anyio


class Api:
    def __init__(self, fail=False):
        self.deleted, self.fail = [], fail

    async def delete(self, chat_id, message_id):
        if self.fail:
            raise RuntimeError("already gone")
        self.deleted.append((chat_id, message_id))


async def test_message_is_deleted_after_the_delay():
    api = Api()
    delete_later(api, 5, 99, delay=0.01)
    assert api.deleted == []
    await asyncio.sleep(0.05)
    assert api.deleted == [(5, 99)]


async def test_a_message_already_gone_is_not_an_error():
    task = delete_later(Api(fail=True), 5, 99, delay=0)
    await asyncio.sleep(0.01)
    assert task.done() and task.exception() is None
