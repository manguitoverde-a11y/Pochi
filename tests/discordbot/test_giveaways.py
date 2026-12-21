"""🎉 Discord giveaways: timing, fair draws that respect the rules, and saving across restarts."""
import random

import pytest

from pochi.discord.giveaways import (DAY, Entrant, Giveaway, GiveawayStore, announce_text, ended_text,
                                     parse_duration, pick_winners, post_text)

pytestmark = pytest.mark.anyio


@pytest.mark.parametrize("text,seconds", [("30m", 1800), ("2h", 7200), ("1d", 86400), ("1h30m", 5400),
                                          ("1w", 604800), (" 90 m ", 5400), ("1M", 60)])
def test_durations(text, seconds):
    assert parse_duration(text) == seconds


@pytest.mark.parametrize("text", ["", "soon", "30s", "0m", "31d", "5x", "1h-3m"])
def test_bad_durations(text):
    assert parse_duration(text) is None


def g(**kw):
    base = dict(id="g1", guild_id=1, channel_id=2, message_id=3, host_id=10, prize="1000 Robux", winners=1,
                ends_at=1_000_000.0)
    base.update(kw)
    return Giveaway(**base)


def people(n, **kw):
    return [Entrant(id=100 + i, **kw) for i in range(n)]


def test_bots_and_the_host_never_win():
    entrants = [Entrant(10), Entrant(11, bot=True), Entrant(12)]
    assert pick_winners(entrants, g(winners=3), now=1_000_000, rng=random.Random(1)) == [12]


def test_role_and_days_in_the_server_are_checked():
    now = 1_000_000.0
    entrants = [Entrant(20, roles=(5,), joined_at=now - 10 * DAY),
                Entrant(21, roles=(), joined_at=now - 10 * DAY),        # missing the role
                Entrant(22, roles=(5,), joined_at=now - 2 * DAY),       # too new
                Entrant(23, roles=(5,), joined_at=None)]                # left the server
    assert pick_winners(entrants, g(winners=5, role_id=5, min_days=7), now=now, rng=random.Random(0)) == [20]


def test_the_draw_is_random_and_has_no_repeats():
    winners = pick_winners(people(50), g(winners=3), now=0, rng=random.Random(7))
    assert len(winners) == len(set(winners)) == 3
    assert winners != pick_winners(people(50), g(winners=3), now=0, rng=random.Random(8))


def test_rerolls_skip_previous_winners():
    assert pick_winners(people(3), g(winners=1), now=0, rng=random.Random(0), exclude={100, 101}) == [102]


def test_the_post_shows_everything_without_pinging():
    text = post_text(g(winners=2, role_id=5, min_days=7))
    assert "🎉 **1000 Robux**" in text and "<@10>" in text and "2 winners" in text and "<t:1000000:R>" in text
    assert "<@&5>" in text and "7+ days" in text and "React with 🎉" in text


def test_ended_and_announcement_texts():
    assert "<@100>" in ended_text(g(), [100]) and "Ended" in ended_text(g(), [100])
    assert announce_text(g(), [100, 101]) == "🎉 <@100>, <@101> won **1000 Robux**! Hosted by <@10>"
    assert "No valid entries" in announce_text(g(), [])


def test_prize_names_cant_sneak_in_pings_or_formatting():
    text = post_text(g(prize="@everyone **free** " + "x" * 300))
    assert "@everyone" not in text.replace("@\u200beveryone", "") and "\\*\\*free\\*\\*" in text
    assert len(g(prize="x" * 300).prize) <= 200


class Db:
    def __init__(self):
        self.kv = {}

    async def kv_get(self, key):
        return self.kv.get(key)

    async def kv_set(self, key, value):
        self.kv[key] = value


async def test_saved_and_back_after_a_restart():
    db = Db()
    store = GiveawayStore(db)
    await store.save(g())
    again = GiveawayStore(db)
    assert (await again.get("g1")).prize == "1000 Robux"
    assert [x.id for x in await again.due(now=1_000_001)] == ["g1"] and await again.due(now=999_999) == []


async def test_newest_in_a_channel_and_old_ones_dropped():
    db = Db()
    store = GiveawayStore(db)
    await store.save(g(id="a", ends_at=100.0))
    await store.save(g(id="b", ends_at=200.0))
    assert (await store.newest(channel_id=2, status="running")).id == "b"
    old = g(id="c", ends_at=0.0, status="ended")
    await store.save(old)
    await store.tidy(now=8 * DAY)
    assert await store.get("c") is None and await store.get("a") is not None
