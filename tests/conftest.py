import pytest


@pytest.fixture
def anyio_backend():
    return "asyncio"


import pytest as _pytest  # noqa: E402
from vid_down.text import messages as _messages  # noqa: E402

_messages.choose = lambda lines: lines[0]   # also while tests are being collected (parametrize reads messages)


@_pytest.fixture(autouse=True)
def predictable_message_pools(monkeypatch):
    """Pochi picks a random line from each message pool. In tests every pool gives its first line, so a test
    can read M.SOMETHING and compare it with what was sent. (Tests that check the randomness opt out.)"""
    from vid_down.text import messages
    monkeypatch.setattr(messages, "choose", lambda lines: lines[0])
