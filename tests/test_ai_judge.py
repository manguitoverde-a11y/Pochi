"""⚖️ The judge: a line that passes every check is read once more by the model, which answers three yes/no
questions (does it mean what it should, does it make sense, is it her voice). Only three yeses keep it."""
import pytest

from pochi.ai import bakeoff as B
from pochi.ai import judge as J
from pochi.ai import writer as W
from pochi.ai.writer import AiLines
from pochi.text import messages as M

pytestmark = pytest.mark.anyio
GOOD = "vas #{pos} en la fila, ya casi te toca 💕"


@pytest.fixture(autouse=True)
def no_hunspell(monkeypatch):
    monkeypatch.setattr(W, "spell_es", None)


@pytest.mark.parametrize("answer, why", [
    ("yes yes yes", None), ("Sí, sí, sí.", None), ("1. yes\n2. yes\n3. yes", None),
    ("no yes yes", "judge: doesn't mean that"), ("yes no yes", "judge: doesn't make sense"),
    ("sí sí no", "judge: not her voice"), ("maybe", "judge: unclear answer"), ("", "judge: unclear answer"),
])
def test_reading_the_verdict(answer, why):
    assert J.verdict(answer) == why


class Engine:
    def __init__(self, *answers):
        self.answers, self.asked = list(answers), []

    async def generate(self, prompt, system="", max_tokens=60, temperature=0.9, timeout=60):
        self.asked.append((system, prompt, max_tokens, temperature))
        return self.answers.pop(0) if self.answers else ""


async def test_the_judge_is_asked_in_the_lines_language_with_what_it_should_mean(monkeypatch):
    monkeypatch.setattr(M, "language", "es")
    eng = Engine("sí sí sí")
    assert await J.judge(eng, GOOD, "pochi", "QUEUED", "es") is None
    system, prompt, max_tokens, temperature = eng.asked[0]
    assert GOOD in prompt and "significa" in prompt and "usted" in prompt
    assert max_tokens <= 12 and temperature == 0


async def test_a_judge_that_breaks_never_keeps_a_line():
    class Broken:
        async def generate(self, *a, **k):
            raise TimeoutError

    assert await J.judge(Broken(), "aww stop it, ur making me blush 🥹", "pochi", "THANKED", "en") \
        == "judge: no answer"


async def test_daily_lines_are_judged_after_passing_the_checks(monkeypatch):
    monkeypatch.setattr(M, "language", "es")
    eng = Engine(GOOD, "sí no sí", GOOD.replace("ya casi", "ya mero casi"), "sí sí sí")
    ai = AiLines(eng, keys=("QUEUED",), rng=lambda: 0.0)
    ai.enabled = ai.judging = True
    await ai.fill_once()
    assert ai.take("pochi", "QUEUED") is None and ai.stats.rejected == 1      # judged: doesn't make sense
    await ai.fill_once()
    assert ai.take("pochi", "QUEUED") == GOOD.replace("ya casi", "ya mero casi")


async def test_a_line_that_fails_the_checks_never_bothers_the_judge(monkeypatch):
    eng = Engine("ur in line 😳")
    ai = AiLines(eng, keys=("QUEUED",), rng=lambda: 0.0)
    ai.enabled = ai.judging = True
    await ai.fill_once()
    assert len(eng.asked) == 1                                                  # only the writing, no judging


async def test_the_bakeoff_judges_every_models_lines_with_one_judge_at_the_end():
    results = [B.Result("a", 1.0, [B.Tried("es", "QUEUED", GOOD, None),
                                  B.Tried("es", "QUEUED", "ur in line", "placeholders []")]),
               B.Result("b", 1.0, [B.Tried("es", "QUEUED", GOOD, None)]),
               B.Result("gone", error="not on the Pi")]
    judge = Engine("sí sí no", "sí sí sí")
    await B.judge_all(results, judge)
    assert results[0].lines[0].why == "judge: not her voice"
    assert results[0].lines[1].why == "placeholders []"                         # already out: not judged
    assert results[1].lines[0].why is None and len(judge.asked) == 2


def test_a_line_the_judge_rejected_can_still_be_starred():
    assert B.usable(B.Tried("es", "QUEUED", GOOD, "judge: not her voice"))


def test_the_switch_turns_judging_on_for_her_real_lines():
    from pochi.ai.switch import AiSwitch
    lines = AiLines(Engine())
    assert lines.judging is False                                               # off unless asked (tests, tools)
    AiSwitch(None, Engine(), lines)
    assert lines.judging is True
