"""Replies to a message or a button tap come in that person's personality."""
from types import SimpleNamespace

import pytest

from vid_down.bot.persona import in_persona
from vid_down.text import messages as M, normal, pochi

pytestmark = pytest.mark.anyio


class Prefs:
    def __init__(self, choice, broken=False):
        self.choice, self.broken = choice, broken

    async def persona(self, uid):
        if self.broken:
            raise RuntimeError("db down")
        return self.choice.get(uid, "pochi")


async def handler():
    return M.NO_LINK


def ev(uid):
    return SimpleNamespace(from_user=SimpleNamespace(id=uid) if uid else None)


async def test_each_person_gets_their_personality():
    prefs = Prefs({7: "normal"})
    assert await in_persona(prefs, ev(7), handler) == normal.NO_LINK
    assert await in_persona(prefs, ev(8), handler) == pochi.NO_LINK[0]
    assert M.persona_var.get() == "pochi"


async def test_falls_back_to_pochi_when_settings_cant_be_read():
    assert await in_persona(Prefs({}, broken=True), ev(7), handler) == pochi.NO_LINK[0]
    assert await in_persona(Prefs({}), ev(None), handler) == pochi.NO_LINK[0]
