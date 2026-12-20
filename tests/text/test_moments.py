"""💕 Moments: now and then Pochi's first reply gets one extra line about the moment (a holiday, coming back
after a while, a streak, a repeated link, the site, the time of day, the boss, a rare line)."""
import datetime as dt

import pytest

from pochi.text import moments as MO

CR = dt.timezone(dt.timedelta(hours=-6))


def at(y, m, d, h=15):
    return dt.datetime(y, m, d, h, 0, tzinfo=CR)


class Always:
    """Every chance hits; the first line of each pool is picked."""
    def random(self):
        return 0.0

    def choice(self, seq):
        return seq[0]


class Never(Always):
    def random(self):
        return 0.999


def ctx(**kw):
    base = dict(now=at(2026, 12, 20), name="Saul", use_name=True, last_seen=None, streak=1, streak_new=False,
                is_boss=False, url="https://example.com/x", repeated=False)
    base.update(kw)
    return MO.Moment(**base)


# --- holidays ------------------------------------------------------------------------------------

@pytest.mark.parametrize("day,key", [
    ((2027, 1, 1), "new_year"), ((2027, 4, 11), "juan_santamaria"), ((2027, 5, 1), "labor"),
    ((2027, 7, 25), "guanacaste"), ((2027, 8, 2), "virgen"), ((2027, 8, 15), "mothers"),
    ((2027, 8, 31), "afro"), ((2027, 9, 15), "independence"), ((2026, 12, 1), "army"),
    ((2026, 12, 25), "christmas"), ((2027, 2, 14), "valentines"), ((2027, 9, 9), "kids"),
    ((2027, 9, 14), "faroles"), ((2027, 10, 31), "halloween"), ((2026, 12, 24), "christmas_eve"),
    ((2026, 12, 31), "new_years_eve"),
])
def test_costa_rican_days(day, key):
    assert MO.holiday(dt.date(*day)) == key


def test_semana_santa_and_fathers_day_move_every_year():
    assert MO.holiday(dt.date(2027, 3, 25)) == "holy_thursday" and MO.holiday(dt.date(2027, 3, 26)) == "good_friday"
    assert MO.holiday(dt.date(2026, 4, 2)) == "holy_thursday"           # easter 2026: april 5
    assert MO.holiday(dt.date(2027, 6, 20)) == "fathers"                # 3rd sunday of june
    assert MO.holiday(dt.date(2027, 6, 13)) is None


def test_a_holiday_line_comes_first():
    line = MO.pick(ctx(now=at(2027, 8, 15)), Always())
    assert line in MO.HOLIDAYS["mothers"] or "mom" in line


# --- names ---------------------------------------------------------------------------------------

@pytest.mark.parametrize("name,cute", [("Saul", "saulito"), ("Pedro", "pedrito"), ("María", "mariita"),
                                       ("Andrea", "andreita"), ("José", "josecito")])
def test_costa_rican_cute_names(name, cute):
    assert MO.cute_name(name) == cute


@pytest.mark.parametrize("name", ["🌸🌸", "Александр", "", None, "Bartholomewxyzz", "x"])
def test_odd_names_fall_back_to_cutie(name):
    assert MO.first_name(name) is None


def test_name_can_be_turned_off():
    for _ in range(20):
        assert MO.call("Saul", use_name=False, rng=Always()) in MO.PET_NAMES


# --- the rest, by priority -----------------------------------------------------------------------

def test_coming_back_after_a_while():
    now = at(2026, 12, 20).timestamp()
    assert MO.pick(ctx(last_seen=now - 2 * 86400), Always()) in [l.format(name="saul") for l in MO.BACK["days"]]
    assert MO.pick(ctx(last_seen=now - 9 * 86400), Always()) in [l.format(name="saul") for l in MO.BACK["week"]]
    assert MO.pick(ctx(last_seen=now - 40 * 86400), Always()) in [l.format(name="saul") for l in MO.BACK["month"]]


def test_a_streak_day_is_celebrated_once():
    assert "3" in MO.pick(ctx(streak=3, streak_new=True), Always())
    assert MO.pick(ctx(streak=3, streak_new=False), Never()) is None
    assert MO.pick(ctx(streak=4, streak_new=True), Never()) is None     # not a milestone


def test_a_repeated_link():
    assert MO.pick(ctx(repeated=True), Always()) == MO.REPEATED[0]


@pytest.mark.parametrize("url,site", [
    ("https://www.tiktok.com/@a/video/1", "tiktok"), ("https://vm.tiktok.com/x", "tiktok"),
    ("https://www.instagram.com/reel/x", "instagram"), ("https://youtu.be/x", "youtube"),
    ("https://www.youtube.com/shorts/x", "shorts"), ("https://x.com/a/status/1", "x"),
    ("https://twitter.com/a/status/1", "x"), ("https://www.reddit.com/r/a", "reddit"),
    ("https://www.facebook.com/x", "facebook"), ("https://www.twitch.tv/x", "twitch"),
    ("https://kick.com/x", "twitch"), ("https://boards.4chan.org/g/thread/1", "chan"),
    ("https://www.pinterest.com/pin/1", "pinterest"), ("https://www.threads.net/@a", "threads"),
    ("https://bsky.app/profile/a", "threads"), ("https://vimeo.com/1", "vimeo"),
    ("https://soundcloud.com/a/b", "soundcloud"), ("https://weird-host.example/v/1", "unknown"),
    ("magnet:?xt=urn:btih:abc", "magnet"),
])
def test_she_knows_the_site(url, site):
    assert MO.site_of(url) == site


def test_4chan_and_unknown_sites_get_the_ew_face():
    assert any("🫪" in l or "ew" in l for l in MO.SITES["chan"])
    assert any("🫪" in l or "ew" in l for l in MO.SITES["unknown"])


@pytest.mark.parametrize("hour,part", [(6, "early"), (9, "morning"), (12, "noon"), (16, "afternoon"),
                                       (21, "night"), (2, "midnight")])
def test_parts_of_the_day(hour, part):
    assert MO.part_of_day(hour) == part


def test_most_of_the_time_there_is_no_extra_line():
    assert MO.pick(ctx(), Never()) is None


def test_every_moment_line_follows_her_guardrails():
    from pochi.ai.writer import NEVER, emoji_count
    pools = [MO.REPEATED, MO.RARE, MO.BOSS, MO.STREAK, *MO.HOLIDAYS.values(), *MO.BACK.values(),
             *MO.SITES.values(), *MO.DAY.values()]
    for pool in pools:
        assert len(pool) >= 2
        for line in pool:
            assert line == line.lower() or "{name}" in line
            assert not any(n in line for n in NEVER) and emoji_count(line) <= 3, line
            assert "\n" not in line and len(line) <= 90, line
