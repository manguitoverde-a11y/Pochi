"""🔒 Discord jail: animal cells that stay with the person, saved roles, and who can't be jailed."""
import random

import pytest

from pochi.discord.jail import (ANIMALS, Cell, JailStore, cell_names, jail_text, pick_animal, release_text,
                                why_not)

pytestmark = pytest.mark.anyio


def test_plenty_of_animals_and_no_repeats_in_the_list():
    assert len(ANIMALS) >= 40 and len({name for _, name in ANIMALS}) == len(ANIMALS)


def test_a_new_cell_gets_an_animal_nobody_in_the_server_has():
    used = {name for _, name in ANIMALS[1:]}
    assert pick_animal(used, random.Random(0)) == ANIMALS[0]


def test_when_every_animal_is_taken_they_get_numbers():
    used = {name for _, name in ANIMALS}
    emoji, name = pick_animal(used, random.Random(0))
    assert name.endswith("-2") and name[:-2] in used


def test_channel_names():
    assert cell_names(Cell("🦆", "duck")) == ("🦆-duck-cell", "🦆 Duck Cell")


def test_texts_ping_nobody_and_keep_the_reason_plain():
    text = jail_text(5, Cell("🦆", "duck"), "spam @everyone **lol**")
    assert "<@5>" in text and "🦆 Duck Cell" in text and "@\u200beveryone" in text and "\\*\\*lol\\*\\*" in text
    assert "<@5>" in release_text(5) and "🔓" in release_text(5)


@pytest.mark.parametrize("kw,reason", [
    (dict(is_self=True), "yourself"), (dict(is_bot=True), "bot"), (dict(is_admin=True), "admin"),
    (dict(above_me=True), "above"), (dict(already=True), "already"),
])
def test_who_cant_be_jailed(kw, reason):
    base = dict(is_self=False, is_bot=False, is_admin=False, above_me=False, already=False)
    base.update(kw)
    assert reason in why_not(**base).lower()


def test_anyone_else_can():
    assert why_not(is_self=False, is_bot=False, is_admin=False, above_me=False, already=False) is None


class Db:
    def __init__(self):
        self.kv = {}

    async def kv_get(self, k):
        return self.kv.get(k)

    async def kv_set(self, k, v):
        self.kv[k] = v


async def test_cells_roles_and_mods_are_saved_per_server():
    db = Db()
    store = JailStore(db)
    gj = await store.get(1)
    gj.mods.add(77)
    gj.category, gj.more = 50, [51, 52]
    gj.cells[5] = Cell("🦆", "duck", text_id=10, voice_id=11)
    gj.saved_roles[5] = [3, 4]
    await store.save(1, gj)
    again = await JailStore(db).get(1)
    assert again.categories() == [50, 51, 52]
    assert again.mods == {77} and again.cells[5].name == "duck" and again.saved_roles[5] == [3, 4]
    assert (await JailStore(db).get(2)).cells == {}   # another server starts empty
    assert again.used_animals() == {"duck"}
