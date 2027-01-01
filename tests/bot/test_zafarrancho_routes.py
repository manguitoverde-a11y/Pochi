"""🃏 /zafarrancho update obeys only the boss, and asks before a game is lost."""
import datetime as dt
from types import SimpleNamespace as NS

import pytest

pytest.importorskip("aiogram")
from pochi.bot import routes_admin as R  # noqa: E402
from pochi.core import zafarrancho as Z  # noqa: E402
from pochi.text import messages as M  # noqa: E402

pytestmark = pytest.mark.anyio
BOSS, FRIEND = 1, 2


class Msg:
    def __init__(self, who=BOSS, age=0):
        self.from_user, self.said, self.edits = NS(id=who), [], []
        self.date = dt.datetime.now(dt.timezone.utc) - dt.timedelta(seconds=age)

    async def answer(self, text, reply_markup=None, **_):
        self.said.append((text, reply_markup))
        return self

    async def edit_text(self, text, reply_markup=None, **_):
        self.edits.append((text, reply_markup))


class Tap:
    def __init__(self, data, who=BOSS, age=0):
        self.data, self.from_user, self.message = data, NS(id=who), Msg(age=age)

    async def answer(self, *a, **k):
        pass


APP = NS(settings=NS(admin_id=BOSS), runner=None)


@pytest.fixture
def ran(monkeypatch):
    calls = []

    async def update(runner, *, confirmed=False):
        calls.append(confirmed)
        return Z.Reply("lost?", ask=True) if not confirmed else Z.Reply("done")
    monkeypatch.setattr(Z, "update", update)
    return calls


async def test_a_friend_cant_update_the_game(ran):
    m, tap = Msg(FRIEND), Tap("zaf:yes", FRIEND)
    await R.zafarrancho_cmd(m, NS(args="update"), APP)
    await R.zafarrancho_answer(tap, APP)
    assert ran == [] and m.said == [(M.NO_LINK, None)] and tap.message.said == tap.message.edits == []


async def test_the_boss_is_asked_with_buttons(ran):
    m = Msg()
    await R.zafarrancho_cmd(m, NS(args=" Update "), APP)
    text, buttons = m.said[-1]
    assert ran == [False] and text == "lost?"
    assert [b.callback_data for row in buttons.inline_keyboard for b in row] == ["zaf:yes", "zaf:no"]


async def test_yes_updates_no_leaves_it_and_an_old_yes_asks_again(ran):
    yes, no, old = Tap("zaf:yes"), Tap("zaf:no"), Tap("zaf:yes", age=3600)
    for tap in (yes, no, old):
        await R.zafarrancho_answer(tap, APP)
    assert ran == [True, False]
    assert yes.message.said[-1] == ("done", None) and no.message.edits == [(M.ZAF_KEPT, None)]
    # a new message: an edited one keeps its old date, so its button would never count
    assert old.message.said[-1][0] == "lost?" and old.message.said[-1][1]


async def test_the_table_message_vanishes_after_ten_minutes(monkeypatch):
    """🧹 Like her other replies, but with time to tap the link and share it."""
    from pochi.bot import autodelete

    async def new_table(**_):
        return Z.Table("RANA-1000", "https://pi.example.ts.net/?mesa=RANA-1000")
    monkeypatch.setattr(Z, "new_table", new_table)
    app = NS(settings=NS(admin_id=BOSS), runner=None, db=NS(kv_get=lambda k: _none()))
    m = Msg()
    with autodelete.tidying(1, 1, tidy=True) as t:
        await R.zafarrancho_cmd(m, NS(args=""), app)
    assert t.after == 600 and m.said[0][0] == M.ZAF_TABLE.format(code="RANA-1000",
                                                                 link="https://pi.example.ts.net/?mesa=RANA-1000")


async def _none():
    return None


async def test_only_the_boss_gets_the_saved_games_and_only_in_private(monkeypatch):
    asked = []

    async def saved_games():
        asked.append(1)
        return Z.Games(b"\x1f\x8bgames", 3)
    monkeypatch.setattr(Z, "saved_games", saved_games)

    class Files(Msg):
        def __init__(self, who=BOSS, chat="private"):
            super().__init__(who)
            self.chat, self.files = NS(type=chat), []

        async def answer_document(self, document, caption=None, **_):
            self.files.append((document.data, document.filename, caption))

    friend, boss, group = Files(FRIEND), Files(), Files(chat="group")
    for m in (friend, boss, group):
        await R.zafarrancho_cmd(m, NS(args="partidas"), APP)
    assert friend.files == group.files == [] and asked == [1]
    assert friend.said == [(M.NO_LINK, None)] and group.said == [(M.ZAF_GAMES_PRIVATE, None)]
    assert boss.files == [(b"\x1f\x8bgames", Z.GAMES_FILE, M.ZAF_GAMES.format(n=3))]
