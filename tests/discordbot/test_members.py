"""👋 Welcome lines and the raid watch (lots of new accounts at once)."""
import random

from pochi.discord.members import RaidWatch, welcome_text


def test_welcome_mentions_them_the_server_and_the_rules():
    text = welcome_text(5, "Cool *Server*", 77, rng=random.Random(0))
    assert "<@5>" in text and "Cool \\*Server\\*" in text and "<#77>" in text


def test_welcome_without_a_rules_channel():
    assert "<#" not in welcome_text(5, "S", None, rng=random.Random(1))


def test_welcome_lines_sound_like_pochi_and_vary():
    lines = {welcome_text(5, "S", 1, rng=random.Random(i)) for i in range(30)}
    assert len(lines) >= 4 and all("😳" not in t and "💋" not in t for t in lines)


def test_ten_joins_in_a_minute_trigger_once():
    w = RaidWatch(limit=10, window=60)
    hits = [w.add(1, when=float(i)) for i in range(15)]
    assert hits.index(True) == 9 and hits.count(True) == 1


def test_slow_joins_never_trigger_and_it_rearms_after_a_quiet_spell():
    w = RaidWatch(limit=3, window=60)
    assert not any(w.add(1, when=i * 40.0) for i in range(10))   # never 3 inside a minute
    w2 = RaidWatch(limit=3, window=60)
    assert [w2.add(1, when=t) for t in (0, 1, 2)] == [False, False, True]
    assert w2.add(1, when=3) is False
    assert [w2.add(1, when=t) for t in (200, 201, 202)] == [False, False, True]


def test_each_server_is_counted_separately():
    w = RaidWatch(limit=2, window=60)
    assert [w.add(1, when=0), w.add(2, when=1)] == [False, False]
