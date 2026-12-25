"""🔁 Pochi picks her lines at random, but never the same one twice until she has used them all."""
import pytest

from pochi.text import messages as M


@pytest.fixture
def real_random(monkeypatch):
    monkeypatch.setattr(M, "choose", M.from_bag)   # conftest makes picks predictable; these tests want the real ones
    M._bags.clear()
    M._last.clear()


def test_every_line_is_used_once_before_any_repeats(real_random):
    lines = tuple(f"line {i}" for i in range(13))
    first = [M.choose(lines) for _ in range(13)]
    assert sorted(first) == sorted(lines)


def test_no_line_twice_in_a_row_when_the_bag_starts_over(real_random):
    lines = ("a", "b", "c")
    picks = [M.choose(lines) for _ in range(300)]
    assert all(x != y for x, y in zip(picks, picks[1:]))


def test_each_new_link_gets_a_different_status_line(real_random):
    from pochi.bot.status import stage_text
    with M.speaking("pochi"):
        texts = [stage_text("checking", seed=f"job{i}") for i in range(len(M.pool("WORKING")))]
        assert len(set(texts)) == len(texts)
        assert stage_text("checking", seed="job0") == texts[0]     # the same job keeps its line while it updates


def test_her_new_spanish_lines_are_in(monkeypatch):
    from pochi.text import pochi_es as P
    assert "tu turno es el #{pos}, prometo no tardar 🤞💕" in P.QUEUED
    assert "toqué la puerta y nadie abrió 🚪 la borraron o es privada" in P.NOT_FOUND
    assert all(len(getattr(P, k)) >= 13 for k in ("THANKED", "QUEUED", "WORKING", "SENDING", "DOWNLOAD_FAILED",
                                                   "NOT_FOUND", "TOO_BIG", "NO_LINK"))
