"""💕 Moments: now and then Pochi's first reply to a link gets one extra line about the moment.

At most one line, picked by priority: a Costa Rican holiday, coming back after a while, a streak, a repeated
link, the site, the time of day, the boss, a rare line. Most links get none, so it stays special.
Only Pochi has moments (the 🎩 Concierge doesn't). Names: their own (saul), a tico cute version (saulito) or
a pet name (cutie); odd names (emoji, another alphabet, very long) always get a pet name."""
from __future__ import annotations

import datetime as dt
import random
import re
from dataclasses import dataclass
from urllib.parse import urlparse

PET_NAMES = ("cutie", "babe")

# How often each kind shows up (when it applies). Checked in this order; the first that hits wins.
CHANCE = {"holiday": 0.5, "back": 1.0, "streak": 1.0, "repeated": 1.0, "site": 0.35, "day": 0.12,
          "boss": 0.06, "rare": 0.02}
STREAK_DAYS = (3, 5, 7, 14, 30, 50, 100)

HOLIDAYS = {
    "new_year": ("first video of the year and it's for me?? 🥺 happy new year {name}",
                 "new year, same obsession with me 🤭 happy new year 💕"),
    "juan_santamaria": ("juan santamaría day 🔥 burning through ur downloads like a hero",
                        "happy juan santamaría day {name} (ง •̀_•́)ง"),
    "holy_thursday": ("semana santa and u're here with me instead of the beach? 😭💕",
                      "holy week, but my downloads are still a sin 🤭"),
    "good_friday": ("good friday and u still came to see me 🥺",
                    "everything's closed today except me, i'm always open for u 😌"),
    "labor": ("labor day and i'm still working for u… only for u 😌",
              "happy labor day {name}, i'm the only one clocked in today 💀"),
    "guanacaste": ("happy guanacaste day 🤠 pura vida {name}",
                   "anexión de guanacaste day, and u annexed my heart 🤭"),
    "virgen": ("day off and u came to see me instead of resting 🥺",
               "happy día de la negrita {name} ✨"),
    "mothers": ("sending videos on mother's day? that's sweet of u 🥺 call ur mom tho 💕",
                "happy mother's day 💕 this one's on me, go hug ur mom {name}"),
    "afro": ("happy día de la persona negra ✨ pura vida {name}",
             "celebrating afro-costa rican culture today, and u 💕"),
    "independence": ("happy independence day {name} 🇨🇷 free like ur taste in videos",
                     "15 de setiembre and u chose me 🥺 viva costa rica"),
    "army": ("no army, just me guarding ur downloads 😌",
             "happy abolición del ejército day, peace and videos for u ✨"),
    "christmas": ("merry christmas {name} 🎄 this one's my gift to u",
                  "christmas and u're with me?? best present ever 😭💕"),
    "christmas_eve": ("nochebuena and u're here with me 🥺 save me some tamales",
                      "it's christmas eve {name}… tamal in one hand, phone in the other 🤭"),
    "new_years_eve": ("last video of the year, gotta end it with me 😌",
                      "31 de diciembre and i'm still ur favorite 🥺 happy new year's eve"),
    "valentines": ("día del amor y la amistad and u came to me 😭💕 i'm blushing",
                   "happy valentine's {name}… is this a date? 🤭",
                   "u spent valentine's with me?? say less 🥺💕"),
    "fathers": ("happy father's day 💕 send ur dad something cute too",
                "father's day and u're here, go hug ur dad after this {name} 🥺"),
    "kids": ("happy día del niño 🎀 u're still a kid at heart, i can tell",
             "día del niño, so this one's extra fun for u (≧◡≦)"),
    "faroles": ("noche de faroles 🏮 lighting up ur downloads",
                "faroles tonight, and u're the brightest one {name} ✨"),
    "halloween": ("happy halloween 🎃 the scariest thing here is ur watch history 💀",
                  "halloween and u're still the cutest thing i've seen today 🤭"),
}
BACK = {
    "days": ("heyyy {name}, u're back (๑˃ᴗ˂)ﻭ",
             "omg hi {name}, i was hoping u'd drop by 💕",
             "look who's back 🤭 hi {name}"),
    "week": ("omg hi stranger 😭 i missed u {name}",
             "a whole week?? {name} i thought u forgot me 🥺",
             "{name}!! where have u been, tell me everything 💕"),
    "month": ("wait… u remembered me?? 🥺 ok i'm emotional",
              "{name}?? it's been forever 😭 come here",
              "a whole month… i kept ur spot warm {name} 💕"),
}
STREAK = ("{n} days in a row… u like me fr 😌",
          "day {n} of u coming back to me 🤭 i'm counting",
          "{n} days straight, {name}, this is a relationship now 😭💕")
REPEATED = ("u sent me this one already 🤭 here, instantly",
            "this one again? i still had it, here u go 💕",
            "rewatching? same, it's that good (≧◡≦)")
SITES = {
    "tiktok": ("another tiktok?? ur brainrot is showing 💀",
               "ok this better be a good one (≧◡≦)",
               "tiktok again {name}… u can't stop and honestly same 🤭"),
    "instagram": ("a reel? u have taste, i'll allow it 🤭",
                  "insta again… someone's been doomscrolling 😌",
                  "a reel for me? u shouldn't have 🥺"),
    "youtube": ("a whole youtube video, just for me? 🥺",
                "youtube?? ok we're getting serious now ✨",
                "a youtube video, {name}? clearing my schedule 😌"),
    "shorts": ("shorts?? tiktok but make it youtube 💀",
               "a short, quick like my heartbeat when u text me 🤭"),
    "x": ("getting it off x before the timeline eats it 😭",
          "x drama? spill it while i download (｡•̀ᴗ-)✧",
          "straight from the bird app 💀 on it"),
    "reddit": ("reddit?? ok intellectual 🤭",
               "straight from the comments section, i love that for u",
               "a reddit link, {name}? someone's been deep in the threads 😌"),
    "facebook": ("facebook?? who sent u this, ur tía? 💀",
                 "a facebook video, peak tía energy 🤭",
                 "facebook… did ur mom share this 😭"),
    "twitch": ("a stream clip? who's ur favorite streamer, tell me 😌",
               "stream clip incoming, hope it's a good moment (≧◡≦)"),
    "pinterest": ("pinterest?? aesthetic era, i see u ✨",
                  "a pin? ur mood board must be so cute 🎀"),
    "threads": ("oh ur on threads? fancy 🤭",
                "ooh, the cool new app, look at u 😌"),
    "vimeo": ("vimeo… ok artsy 🎀",
              "vimeo?? someone has culture ✨"),
    "soundcloud": ("a song?? ooh what are we listening to 🎧",
                   "music for me? ur taste better be good {name} 🤭"),
    "magnet": ("a movie night?? save me a seat 🥺🍿",
               "pirate era unlocked (ง •̀_•́)ง",
               "ooh what are we watching tonight, {name}? 🤭"),
    "chan": ("4chan?? ew… i'm wearing gloves for this one 🫪",
             "oh no. oh no no no. ok fine, but i'm not looking 💀",
             "where do u even find these 😭 downloading with my eyes closed",
             "4chan… i'm gonna need a shower after this (╥﹏╥)"),
    "unknown": ("ew, where did u find this site 🫪 ok… for u",
                "never heard of this place 💀 holding my nose and trying",
                "this site looks sketchy {name} 🫪 but i'll try for u"),
}
DAY = {
    "early": ("up this early?? who are u (≧◡≦)",
              "the sun's barely up and u're thinking of me 🥺"),
    "morning": ("good morning {name}, first one of the day? ✨",
                "morning cutie, did u even have coffee yet 🤭"),
    "noon": ("lunch break scrolling? i see u 🤭",
             "videos with lunch? i'll be ur lunch date 😌"),
    "afternoon": ("afternoon slump? i got u 😌",
                  "a little afternoon treat, coming right up ✨"),
    "night": ("cozy night videos, my favorite kind ✨",
              "night time and u came to me 🥺 good choice"),
    "midnight": ("it's this late and u're sending me videos 🫪 go to sleep… after this one",
                 "can't sleep, {name}? me neither 🥺",
                 "midnight scrolling again 💀 i won't tell anyone"),
}
BOSS = ("anything for u boss 😌",
        "the boss himself?? dropping everything 🎀",
        "for u, boss, i always go first 💕")
RARE = ("ok random but… i really like it when u text me 🤭",
        "not me getting excited every time u send a link 😭",
        "fun fact: u're my favorite person to download for (｡•̀ᴗ-)✧",
        "i'd download the whole internet for u, just saying 💕")


@dataclass
class Moment:
    now: dt.datetime          # in Costa Rica time
    name: str | None          # their Telegram first name
    use_name: bool
    last_seen: float | None   # their previous visit (epoch seconds), before this one
    streak: int               # days in a row with a link
    streak_new: bool          # this is their first link today (the streak just grew)
    is_boss: bool
    url: str
    repeated: bool            # Pochi already has this link


# --- dates ---------------------------------------------------------------------------------------

def _easter(year: int) -> dt.date:
    """Gregorian Easter Sunday (the anonymous algorithm)."""
    a, b, c = year % 19, year // 100, year % 100
    d, e = b // 4, b % 4
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, k = c // 4, c % 4
    m = (32 + 2 * e + 2 * i - h - k) % 7
    n = (a + 11 * h + 22 * m) // 451
    month = (h + m - 7 * n + 114) // 31
    day = (h + m - 7 * n + 114) % 31 + 1
    return dt.date(year, month, day)


FIXED = {(1, 1): "new_year", (2, 14): "valentines", (4, 11): "juan_santamaria", (5, 1): "labor",
         (7, 25): "guanacaste", (8, 2): "virgen", (8, 15): "mothers", (8, 31): "afro", (9, 9): "kids",
         (9, 14): "faroles", (9, 15): "independence", (10, 31): "halloween", (12, 1): "army",
         (12, 24): "christmas_eve", (12, 25): "christmas", (12, 31): "new_years_eve"}


def holiday(day: dt.date) -> str | None:
    """Costa Rica's holidays (on their exact date, they don't move) plus a few loved non-official days."""
    if (day.month, day.day) in FIXED:
        return FIXED[(day.month, day.day)]
    easter = _easter(day.year)
    if day == easter - dt.timedelta(days=3):
        return "holy_thursday"
    if day == easter - dt.timedelta(days=2):
        return "good_friday"
    if day.month == 6 and day.weekday() == 6 and 15 <= day.day <= 21:   # 3rd sunday of june
        return "fathers"
    return None


def part_of_day(hour: int) -> str:
    if 5 <= hour < 8:
        return "early"
    if 8 <= hour < 12:
        return "morning"
    if 12 <= hour < 14:
        return "noon"
    if 14 <= hour < 19:
        return "afternoon"
    if 19 <= hour < 24:
        return "night"
    return "midnight"


# --- sites ---------------------------------------------------------------------------------------

_HOSTS = (("youtube.com/shorts", "shorts"), ("tiktok.com", "tiktok"), ("instagram.com", "instagram"),
          ("youtu.be", "youtube"), ("youtube.com", "youtube"), ("x.com", "x"), ("twitter.com", "x"),
          ("reddit.com", "reddit"), ("redd.it", "reddit"), ("facebook.com", "facebook"), ("fb.watch", "facebook"),
          ("twitch.tv", "twitch"), ("kick.com", "twitch"), ("4chan.org", "chan"), ("4channel.org", "chan"),
          ("pinterest.", "pinterest"), ("pin.it", "pinterest"), ("threads.net", "threads"),
          ("threads.com", "threads"), ("bsky.app", "threads"), ("vimeo.com", "vimeo"),
          ("soundcloud.com", "soundcloud"))


def site_of(url: str) -> str:
    """Which site a link is from ('unknown' for anything she doesn't recognise)."""
    if (url or "").lower().startswith("magnet:"):
        return "magnet"
    parsed = urlparse(url or "")
    where = (parsed.netloc.lower().removeprefix("www.").removeprefix("m.") + parsed.path.lower())
    for needle, site in _HOSTS:
        if needle in where:
            return site
    return "unknown"


# --- names ---------------------------------------------------------------------------------------

def first_name(name: str | None) -> str | None:
    """'Saul 🌸 R.' -> 'saul'; None when it's odd (only emoji, another alphabet, very long or very short)."""
    word = (name or "").strip().split(" ")[0] if name else ""
    word = re.sub(r"[^\w]", "", word)
    if not 2 <= len(word) <= 12 or not re.fullmatch(r"[A-Za-zÀ-ÿ]+", word):
        return None
    return word.lower()


def cute_name(name: str | None) -> str | None:
    """The tico cute version: saul -> saulito, pedro -> pedrito, maría -> mariita, josé -> josecito."""
    word = first_name(name)
    if word is None:
        return None
    plain = word.translate(str.maketrans("áéíóú", "aeiou"))
    if plain.endswith("a"):
        return plain[:-1] + "ita"
    if plain.endswith("o"):
        return plain[:-1] + "ito"
    if plain.endswith("e"):
        return plain + "cito"
    if plain[-1] in "iu":
        return plain
    return plain + "ito"


def call(name: str | None, use_name: bool = True, rng=random) -> str:
    """What she calls them this time: their name, their cute name, or a pet name."""
    word = first_name(name) if use_name else None
    roll = rng.random()
    if word and roll < 0.4:
        return word
    if word and roll < 0.65:
        return cute_name(name) or word
    return rng.choice(PET_NAMES)


# --- picking -------------------------------------------------------------------------------------

def _gap_kind(m: Moment) -> str | None:
    if not m.last_seen:
        return None
    days = (m.now.timestamp() - m.last_seen) / 86400
    return "month" if days >= 30 else "week" if days >= 7 else "days" if days >= 1 else None


def pick(m: Moment, rng=random) -> str | None:
    """The moment line for this link, or None (most of the time)."""
    def hit(kind: str) -> bool:
        return rng.random() < CHANCE[kind]

    pool = None
    day = holiday(m.now.date())
    gap = _gap_kind(m)
    if day and hit("holiday"):
        pool = HOLIDAYS[day]
    elif gap and hit("back"):
        pool = BACK[gap]
    elif m.streak_new and m.streak in STREAK_DAYS and hit("streak"):
        pool = STREAK
    elif m.repeated and hit("repeated"):
        pool = REPEATED
    elif hit("site"):
        pool = SITES[site_of(m.url)]
    elif hit("day"):
        pool = DAY[part_of_day(m.now.hour)]
    elif m.is_boss and hit("boss"):
        pool = BOSS
    elif hit("rare"):
        pool = RARE
    if pool is None:
        return None
    return rng.choice(pool).format(name=call(m.name, m.use_name, rng), n=m.streak)
