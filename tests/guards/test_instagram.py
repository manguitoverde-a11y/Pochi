import random

import pytest

from pochi.config import load_settings
from pochi.core.errors import InstagramResting, SessionExpired, SiteCoolingDown
from pochi.guards.instagram import InstagramGuard
from pochi.guards.session import SessionState, detect_rate_limit, detect_session_death
from pochi.storage.db import Database

pytestmark = pytest.mark.anyio


class Clock:
    def __init__(self, t=1_000_000.0):
        self.t = t

    def __call__(self):
        return self.t

    def advance(self, s):
        self.t += s


def settings(**over):
    env = {"BOT_TOKEN": "1:a", "POCHI_ADMIN_ID": "1",
           "POCHI_IG_USER_AGENT": "UA/1"}
    env.update({"POCHI_" + k.upper(): str(v) for k, v in over.items()})
    return load_settings(env)


@pytest.fixture
async def db(tmp_path):
    d = await Database.open(tmp_path / "g.db")
    yield d
    await d.close()


@pytest.fixture
def clock():
    return Clock()


def guard(db, clock, **over):
    return InstagramGuard(db, SessionState(db, clock), settings(**over), clock=clock, rng=random.Random(0))


async def test_pacing_gap_between_jobs(db, clock):
    g = guard(db, clock)
    assert await g.is_ready()
    await g.begin_job(); await g.end_request()
    st = await g.status()
    assert st.state == "waiting" and not await g.is_ready() and 60 <= st.until - clock() <= 180
    clock.advance(181)
    assert await g.is_ready()


async def test_budget_cap(db, clock):
    g = guard(db, clock, ig_daily_budget=3, ig_min_gap_s=0, ig_max_gap_s=0)
    for _ in range(3):
        await g.begin_job(); await g.end_request(); clock.advance(1)
    assert (await g.status()).state == "budget" and not await g.is_ready()   # waits in line
    with pytest.raises(SiteCoolingDown):
        await g.begin_job()
    clock.advance(24 * 3600)
    await g.begin_job()
    assert (await g.status()).used_today == 1


async def test_cooldown_escalates_and_caps(db, clock):
    g = guard(db, clock)
    durations = []
    for _ in range(6):
        with pytest.raises(SiteCoolingDown):
            await g.inspect("HTTP 429 Too Many Requests")
        st = await db.site_state_get("instagram")
        durations.append(st.cooldown_until - clock())
        clock.advance(60)
    assert 1800 <= durations[0] <= 3600 and 3600 <= durations[1] <= 7200 and 7200 <= durations[2] <= 14400
    assert max(durations) <= 43200
    assert (await g.status()).state == "cooling"
    with pytest.raises(SiteCoolingDown):
        await g.begin_job()


async def test_strikes_reset_after_24h(db, clock):
    g = guard(db, clock)
    with pytest.raises(SiteCoolingDown):
        await g.inspect("please wait a few minutes")
    clock.advance(25 * 3600)
    with pytest.raises(SiteCoolingDown):
        await g.inspect("rate limit")
    assert (await db.site_state_get("instagram")).strikes == 1


async def test_cooldown_survives_restart(db, clock):
    with pytest.raises(SiteCoolingDown):
        await guard(db, clock).inspect("429")
    assert (await guard(db, clock).status()).state == "cooling"


async def test_inspect_clean_text_passes(db, clock):
    await guard(db, clock).inspect("[instagram][info] all good")


async def test_session_death_sets_needs_cookies_once(db, clock):
    g = guard(db, clock)
    with pytest.raises(SessionExpired) as e1:
        await g.inspect("... challenge_required ...")
    with pytest.raises(SessionExpired) as e2:
        await g.inspect("login_required")
    assert e1.value.first_detection and not e2.value.first_detection
    with pytest.raises(SessionExpired):
        await g.begin_job()
    assert (await g.status()).state == "needs_cookies"
    await SessionState(db, clock).clear("instagram")
    assert (await g.status()).state == "ok"


class FakeHttp:
    def __init__(self):
        self.calls = []

    async def final_url(self, url, *, headers=None, cookie_file=None, timeout=20):
        self.calls.append((url, dict(headers or {}), cookie_file))
        return "https://www.instagram.com/reel/ABC/?igsh=1"


async def test_share_resolution_counts_pacing_not_budget(db, clock):
    g = guard(db, clock)
    http = FakeHttp()
    out = await g.resolve_share("https://www.instagram.com/share/xyz", http)
    assert out == "https://www.instagram.com/reel/ABC/"
    assert http.calls[0][1]["User-Agent"] == "UA/1"
    st = await g.status()
    assert st.state == "waiting" and st.used_today == 0


class LoginWallHttp(FakeHttp):
    """Without cookies Instagram sends the stranger to the login page; with them, to the reel."""
    async def final_url(self, url, *, headers=None, cookie_file=None, timeout=20):
        self.calls.append((url, dict(headers or {}), cookie_file))
        return "https://www.instagram.com/reel/ABC/" if cookie_file else "https://www.instagram.com/accounts/login/?next=x"


async def test_a_share_link_opens_without_the_account_first(db, clock):
    """Share links (what the Instagram app copies) gave up on the spot when her account was logged out, and
    always used the account: the 1-second failure the boss saw."""
    g = guard(db, clock)
    await SessionState(db, clock).mark_needs_cookies("instagram")
    http = FakeHttp()
    assert await g.resolve_share("https://www.instagram.com/share/xyz", http) == "https://www.instagram.com/reel/ABC/"
    assert len(http.calls) == 1 and http.calls[0][2] is None       # no cookies: her account wasn't used


async def test_a_share_link_uses_the_account_only_if_it_has_to(db, clock, tmp_path):
    g = guard(db, clock)
    http = LoginWallHttp()
    out = await g.resolve_share("https://www.instagram.com/share/xyz", http, cookies=tmp_path / "c.txt")
    assert out == "https://www.instagram.com/reel/ABC/" and [c[2] for c in http.calls] == [None, tmp_path / "c.txt"]


async def test_a_share_link_behind_a_login_with_no_usable_account(db, clock, tmp_path):
    g = guard(db, clock)
    await g.set_paused(True)
    with pytest.raises(InstagramResting):
        await g.resolve_share("https://www.instagram.com/share/xyz", LoginWallHttp(), cookies=tmp_path / "c.txt")
    await g.set_paused(False)
    await SessionState(db, clock).mark_needs_cookies("instagram")
    with pytest.raises(SessionExpired):
        await g.resolve_share("https://www.instagram.com/share/xyz", LoginWallHttp(), cookies=tmp_path / "c.txt")
    assert await g.paused() is None                              # a stranger's login wall pauses nothing


def test_detectors():
    assert detect_session_death("x", "HTTP Error 401: Unauthorized ... login")
    assert not detect_session_death("x", "HTTP Error 404")
    assert detect_session_death("instagram", "redirect to login page")
    assert detect_rate_limit("Too Many Requests") and not detect_rate_limit("fine")


async def test_resting_or_over_budget_jobs_wait_instead_of_failing(db, clock):
    g = guard(db, clock, ig_daily_budget=1)
    assert await g.is_ready()
    await g.begin_job()
    await g.end_request()
    clock.advance(10_000)                          # pacing gap over, but the day's 1 download is used
    assert (await g.status()).state == "budget"
    assert not await g.is_ready()                  # the job stays in line
    clock.advance(86_400)
    assert await g.is_ready()


async def test_cooling_down_also_waits(db, clock):
    g = guard(db, clock)
    with pytest.raises(SiteCoolingDown):
        await g.inspect("Please wait a few minutes before you try again")
    assert not await g.is_ready()


async def test_expired_session_does_not_wait(db, clock):
    g = guard(db, clock)
    await g.sessions.mark_needs_cookies("instagram")
    assert await g.is_ready()                      # let it through so it fails and the boss is told


async def test_estimate_counts_the_rest_and_the_links_ahead(db, clock):
    g = guard(db, clock, ig_min_gap_s=60, ig_max_gap_s=180)
    assert await g.estimated_wait(ahead=0) is None            # free right now
    assert await g.estimated_wait(ahead=2) == 240             # 2 links ahead x ~2 min gap
    with pytest.raises(SiteCoolingDown):
        await g.inspect("Please wait a few minutes before you try again")
    until = (await g.status()).until
    assert await g.estimated_wait(ahead=1) == pytest.approx(until - clock() + 120)


async def test_boss_can_change_the_daily_budget(db, clock):
    g = guard(db, clock)
    assert await g.daily_budget() == 40
    assert await g.set_daily_budget(60) == 60
    assert await guard(db, clock).daily_budget() == 60        # saved, survives restarts
    assert await g.set_daily_budget(1000) == 200 and await g.set_daily_budget(0) == 5   # kept sensible


async def test_a_coffee_break_after_a_streak_of_links(db, clock):
    """☕ After 8 to 12 Instagram links in a row, a 10 to 20 minute pause, like putting the phone down."""
    g = guard(db, clock, ig_min_gap_s=0, ig_max_gap_s=0)
    gaps = []
    for _ in range(30):
        await g.begin_job()
        await g.end_request()
        st = await g.status()
        gap = (st.until - clock()) if st.state == "waiting" else 0
        gaps.append(gap)
        clock.advance(gap + 1)
    breaks = [i for i, gap in enumerate(gaps) if gap > 0]
    assert breaks and all(600 <= gaps[i] <= 1200 for i in breaks)
    streaks = [b - a for a, b in zip([-1] + breaks, breaks)]
    assert all(8 <= n <= 12 for n in streaks)


async def test_a_long_quiet_spell_counts_as_a_break(db, clock):
    g = guard(db, clock, ig_min_gap_s=0, ig_max_gap_s=0)
    for _ in range(7):
        await g.begin_job(); await g.end_request()
    clock.advance(30 * 60)                                  # nobody sent anything for half an hour
    for _ in range(7):
        await g.begin_job(); await g.end_request()
        assert (await g.status()).state == "ok"           # the streak started over


def _cr(hour, minute=0):
    """A clock reading at this hour in Costa Rica (UTC-6)."""
    import datetime as dt
    t = dt.datetime(2026, 12, 27, hour, minute, tzinfo=dt.timezone(dt.timedelta(hours=-6)))
    return Clock(t.timestamp())


@pytest.mark.parametrize("hour", [2, 3, 5])
async def test_night_rest_from_2_to_6_am(db, hour):
    """🌙 No Instagram from 2 to 6 am Costa Rica time: links wait in line until morning."""
    c = _cr(hour, 30)
    g = guard(db, c)
    st = await g.status()
    assert st.state == "waiting" and not await g.is_ready()
    assert st.until == _cr(6)()


@pytest.mark.parametrize("hour", [1, 6, 14, 23])
async def test_she_works_outside_the_night_rest(db, hour):
    assert await guard(db, _cr(hour, 30)).is_ready()


async def test_the_arrival_time_at_night_counts_until_morning(db):
    c = _cr(3)
    g = guard(db, c)
    assert await g.estimated_wait(ahead=0) >= 3 * 3600


def test_a_redirect_to_the_home_page_means_her_session_is_gone():
    """Seen after Instagram logged her out: Pochi kept failing friends' links instead of asking for cookies."""
    assert detect_session_death("instagram", "[instagram][error] HTTP redirect to home page (https://www.instagram.com/)")
    assert not detect_session_death("instagram", "[instagram][error] HTTP Error 404: Not Found")


async def test_pause_switch_is_remembered(db, clock):
    g = guard(db, clock)
    assert await g.paused() is None
    await g.set_paused(True)
    assert await g.paused() == "boss"
    await g.set_paused(False)
    assert await g.paused() is None


def test_the_broken_site_alert_stays_quiet_while_paused():
    from pochi.core.metrics import broken_alert
    rs = [{"ok": 0, "error": "Instagram account paused", "domain": "instagram.com"}] * 5
    assert broken_alert("instagram", rs) is None


def test_the_boss_hears_she_paused_the_account_herself():
    from pochi.core.summary import session_alert
    text = session_alert("instagram", "auto")
    assert "paused" in text and "/settings" in text and "/cookies" in text and "public posts" in text.lower()
    assert "/cookies" in session_alert("x", None) and "paused" not in session_alert("x", None)


async def test_the_rest_caused_by_stranger_tries_is_lifted_once(db, clock):
    """The update clears the rest the cookie-less tries caused, once; a later real rest stays."""
    g = guard(db, clock)
    st = await db.site_state_get("instagram")
    st.cooldown_until = clock() + 12 * 3600
    await db.site_state_put(st)
    await g.lift_stranger_rest_once()
    assert (await g.status()).state != "cooling"
    st.cooldown_until = clock() + 3600
    await db.site_state_put(st)
    await g.lift_stranger_rest_once()
    assert (await g.status()).state == "cooling"


def test_no_broken_site_alert_for_a_session_the_boss_already_heard_about():
    from pochi.core.metrics import broken_alert
    rs = [{"ok": 0, "error": "Instagram session expired (send new cookies with /cookies)", "domain": "instagram.com"}] * 5
    assert broken_alert("instagram", rs) is None
