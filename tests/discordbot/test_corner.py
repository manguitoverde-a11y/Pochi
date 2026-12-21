"""🦆 Discord corner (a time-out corner): animal threads that stay with the person, cases, saved roles."""
import random

import pytest

from pochi.discord.corner import (ANIMALS, CornerStore, Spot, case_text, channel_note, pick_animal,
                                  release_text, thread_name, why_not)

pytestmark = pytest.mark.anyio


def test_plenty_of_animals_and_no_repeats():
    assert len(ANIMALS) >= 40 and len({n for _, n in ANIMALS}) == len(ANIMALS)


def test_a_new_person_gets_an_animal_nobody_has():
    used = {n for _, n in ANIMALS[1:]}
    assert pick_animal(used, random.Random(0)) == ANIMALS[0]


def test_all_taken_means_numbered_animals():
    emoji, name = pick_animal({n for _, n in ANIMALS}, random.Random(0))
    assert name.endswith("-2")


def test_thread_names():
    assert thread_name(Spot("🦆", "duck")) == "🦆 Duck's Corner"
    assert thread_name(Spot("🦆", "duck-2")) == "🦆 Duck 2's Corner"


def test_the_case_note_says_what_is_going_on():
    text = case_text(5, Spot("🦆", "duck", cases=2), "spam @everyone **lol**", when=1_000_000)
    assert text.startswith("🦆 **Case #2 for <@5>**")
    assert "**Why:** spam @\u200beveryone \\*\\*lol\\*\\*" in text
    assert "**When:** <t:1000000:f>" in text and "moderator" in text and "roles" in text
    assert "Sent by" not in text   # who sent them is only in the private log


def test_release_and_channel_notes():
    assert "<@5>" in release_text(5) and "by" not in release_text(5)
    assert "corner" in channel_note().lower()


@pytest.mark.parametrize("kw,word", [(dict(is_self=True), "yourself"), (dict(is_bot=True), "bot"),
                                     (dict(is_admin=True), "admin"), (dict(above_me=True), "above"),
                                     (dict(already=True), "already")])
def test_who_cant_be_sent(kw, word):
    base = dict(is_self=False, is_bot=False, is_admin=False, above_me=False, already=False)
    base.update(kw)
    assert word in why_not(**base).lower()


class Db:
    def __init__(self):
        self.kv = {}

    async def kv_get(self, k):
        return self.kv.get(k)

    async def kv_set(self, k, v):
        self.kv[k] = v


async def test_everything_is_saved_by_id_per_server():
    db = Db()
    gc = await CornerStore(db).get(1)
    gc.role, gc.channel = 40, 41
    gc.mods.add(77)
    gc.spots[5] = Spot("🦆", "duck", thread_id=900, cases=3)
    gc.saved_roles[5] = [3, 4]
    await CornerStore(db).save(1, gc)
    again = await CornerStore(db).get(1)
    assert (again.role, again.channel, again.mods) == (40, 41, {77})
    assert again.spots[5].thread_id == 900 and again.spots[5].cases == 3 and again.saved_roles[5] == [3, 4]
    assert (await CornerStore(db).get(2)).spots == {}
