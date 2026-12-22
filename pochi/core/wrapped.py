"""🎁 Pochi Wrapped: from Dec 25 at 10 am until New Year's Eve, every friend gets a picture card of their year with
her, in their voice and the boss's language, with a 🙈 button to skip it next year.

Pochi keeps only totals (no dates), so the card shows what those can tell: downloads, videos and photos, favourite
sites, days since they met, and the best streak. Each card goes out once, even across restarts."""
from __future__ import annotations

import datetime as dt
import io
import json
import logging
import random
from dataclasses import dataclass
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

from ..text import messages as M
from .metrics import plain_name

log = logging.getLogger(__name__)
CR = dt.timezone(dt.timedelta(hours=-6))   # Costa Rica: no daylight saving
SEND_HOUR = 10
OPT_OUT = "wrapped_off"
OPT_OUT_BUTTON_DATA = "wrapped:off"
SENT_KV = "wrapped_sent_{year}"
FONTS = Path(__file__).resolve().parent.parent / "assets" / "fonts"
W, H, S = 1080, 1350, 2          # the card, drawn at twice the size and scaled down for smooth edges
PINK, PURPLE, INK, SOFT = (255, 143, 199), (124, 92, 255), (60, 30, 90), (120, 90, 150)
NAMES = {"tiktok": "TikTok", "youtube": "YouTube", "instagram": "Instagram", "x": "X", "twitter": "X",
         "reddit": "Reddit", "facebook": "Facebook", "pinterest": "Pinterest", "twitch": "Twitch", "kick": "Kick",
         "bluesky": "Bluesky", "threads": "Threads", "tumblr": "Tumblr", "pixiv": "Pixiv", "seedr": "Torrents"}


@dataclass
class Year:
    year: int
    downloads: int
    videos: int
    images: int
    megabytes: int
    top_sites: list[tuple[str, int]]
    days_together: int
    best_streak: int


def due_year(now: float) -> int | None:
    """The year whose Wrapped goes out now (Dec 25, 10 am, until Dec 31), else None."""
    t = dt.datetime.fromtimestamp(now, CR)
    if t.month == 12 and (t.day > 25 or (t.day == 25 and t.hour >= SEND_HOUR)):
        return t.year
    return None


def site_name(site: str) -> str:
    return NAMES.get(site.lower(), plain_name(site) if "." in site else site.capitalize())


async def gather(db, user_id: int, now: float) -> Year | None:
    """Their year in numbers, or None if Pochi never delivered anything to them."""
    from ..bot.mood import best_streak
    profile = await db.user_profile(user_id)
    if not profile or not profile.get("downloads"):
        return None
    sites: dict[str, int] = {}
    for site, (ok, _failed) in (await db.stats_for(user_id)).items():
        if ok:
            name = site_name(site)
            sites[name] = sites.get(name, 0) + ok
    top = sorted(sites.items(), key=lambda kv: (-kv[1], kv[0]))[:3]
    today = dt.datetime.fromtimestamp(now, CR).date()
    first = profile.get("first_seen")
    days = (today - dt.datetime.fromtimestamp(first, CR).date()).days if first else 0
    return Year(today.year, profile["downloads"], profile.get("videos") or 0, profile.get("images") or 0,
                (profile.get("bytes") or 0) // 1_000_000, top, max(0, days), await best_streak(db, user_id))


# ---- the picture ------------------------------------------------------------------------------------------

def _font(weight: str, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(FONTS / f"Poppins-{weight}.ttf"), size * S)


def _number(n: int) -> str:
    text = f"{n:,}"
    return text.replace(",", ".") if M.language == "es" else text


def _fit(draw, text: str, weight: str, size: int, width: int) -> ImageFont.FreeTypeFont:
    """The biggest size up to `size` that fits in `width` (big numbers, long site names)."""
    while size > 12:
        font = _font(weight, size)
        if draw.textlength(text, font=font) <= width * S:
            return font
        size -= 2
    return _font(weight, 12)


def _heart(draw, cx: float, cy: float, r: float, fill) -> None:
    cx, cy, r = cx * S, cy * S, r * S
    draw.ellipse((cx - r, cy - r * 0.9, cx, cy + r * 0.1), fill=fill)
    draw.ellipse((cx, cy - r * 0.9, cx + r, cy + r * 0.1), fill=fill)
    draw.polygon([(cx - r * 0.97, cy - r * 0.25), (cx + r * 0.97, cy - r * 0.25), (cx, cy + r * 1.05)], fill=fill)


def _sparkle(draw, cx: float, cy: float, r: float, fill) -> None:
    cx, cy, r = cx * S, cy * S, r * S
    k = r * 0.22
    draw.polygon([(cx, cy - r), (cx + k, cy - k), (cx + r, cy), (cx + k, cy + k), (cx, cy + r), (cx - k, cy + k),
                  (cx - r, cy), (cx - k, cy - k)], fill=fill)


def _background(year: int) -> Image.Image:
    small = Image.new("RGB", (W // 4, H // 4))
    px = small.load()
    for y in range(small.height):
        t = y / (small.height - 1)
        for x in range(small.width):
            u = min(1.0, t * 0.85 + x / small.width * 0.15)
            px[x, y] = tuple(round(a + (b - a) * u) for a, b in zip(PINK, PURPLE))
    glow = Image.new("RGBA", small.size, (0, 0, 0, 0))
    g = ImageDraw.Draw(glow)
    rng = random.Random(year)   # the same soft lights for everyone in a year
    for _ in range(9):
        x, y, r = rng.uniform(0, small.width), rng.uniform(0, small.height), rng.uniform(20, 70)
        g.ellipse((x - r, y - r, x + r, y + r), fill=(255, 255, 255, rng.randint(25, 60)))
    glow = glow.filter(ImageFilter.GaussianBlur(14))
    small = Image.alpha_composite(small.convert("RGBA"), glow)
    return small.resize((W * S, H * S), Image.BICUBIC)


def _panel(card: Image.Image, box: tuple[int, int, int, int], alpha: int = 235) -> None:
    layer = Image.new("RGBA", card.size, (0, 0, 0, 0))
    x0, y0, x1, y1 = (v * S for v in box)
    ImageDraw.Draw(layer).rounded_rectangle((x0, y0, x1, y1), radius=44 * S, fill=(255, 255, 255, alpha))
    card.alpha_composite(layer)


def _centered(draw, cx: int, y: int, text: str, font, fill) -> None:
    draw.text((cx * S, y * S), text, font=font, fill=fill, anchor="mt")


def render(y: Year, persona: str = "pochi") -> bytes:
    """The card as a PNG (1080×1350, the size phones show best)."""
    with M.speaking(persona):
        words = {k: M.__getattr__(f"WRAPPED_{k}") for k in
                 ("TITLE", "DOWNLOADS", "VIDEOS", "PHOTOS", "SITES", "DAYS", "STREAK", "FOOTER")}
    card = _background(y.year)
    draw = ImageDraw.Draw(card)
    rng = random.Random(y.year + 1)
    for i in range(12):   # in the corners, clear of the title
        x = rng.uniform(30, 110) if i % 2 else rng.uniform(W - 110, W - 30)
        _sparkle(draw, x, rng.uniform(30, 230), rng.uniform(6, 16), (255, 255, 255, 230))

    _centered(draw, W // 2, 70, "POCHI WRAPPED", _font("Medium", 30), (255, 255, 255))
    title = words["TITLE"].format(year=y.year)
    _centered(draw, W // 2, 118, title, _fit(draw, title, "Bold", 76, W - 120), (255, 255, 255))

    # the big number
    _panel(card, (60, 250, W - 60, 520))
    big = _number(y.downloads)
    _centered(draw, W // 2, 282, big, _fit(draw, big, "Bold", 150, W - 200), PURPLE)
    _centered(draw, W // 2, 455, words["DOWNLOADS"], _fit(draw, words["DOWNLOADS"], "Medium", 40, W - 200), SOFT)

    # videos · photos
    half = (W - 60 * 2 - 30) // 2
    for i, (n, label) in enumerate(((y.videos, words["VIDEOS"]), (y.images, words["PHOTOS"]))):
        x0 = 60 + i * (half + 30)
        _panel(card, (x0, 550, x0 + half, 720))
        text = _number(n)
        _centered(draw, x0 + half // 2, 572, text, _fit(draw, text, "Bold", 80, half - 60), PINK if i else PURPLE)
        _centered(draw, x0 + half // 2, 670, label, _fit(draw, label, "Medium", 32, half - 60), SOFT)

    # favourite sites
    _panel(card, (60, 750, W - 60, 1040))
    draw.text((100 * S, 775 * S), words["SITES"], font=_fit(draw, words["SITES"], "Medium", 32, W - 200), fill=SOFT)
    most = max((n for _, n in y.top_sites), default=1) or 1
    shown = y.top_sites[:3]
    for i, (name, n) in enumerate(shown):
        row = 835 + (3 - len(shown)) * 33 + i * 66   # fewer than 3: centred in the panel
        draw.text((100 * S, row * S), f"{i + 1}", font=_font("Bold", 44), fill=PINK)
        bar_x0, bar_x1 = 160, W - 260
        filled = bar_x0 + max(24, round((bar_x1 - bar_x0) * n / most))
        bar = Image.new("RGBA", card.size, (0, 0, 0, 0))
        ImageDraw.Draw(bar).rounded_rectangle((bar_x0 * S, (row + 6) * S, filled * S, (row + 52) * S),
                                              radius=23 * S, fill=(*(PURPLE if i == 0 else PINK), 95))
        card.alpha_composite(bar)
        draw.text(((bar_x0 + 18) * S, (row + 29) * S), name, font=_fit(draw, name, "Bold", 36, bar_x1 - bar_x0 - 40),
                  fill=INK, anchor="lm")
        draw.text(((W - 100) * S, (row + 29) * S), _number(n), font=_font("Medium", 34), fill=SOFT, anchor="rm")

    # days together · best streak
    for i, (n, label) in enumerate(((y.days_together, words["DAYS"]), (y.best_streak, words["STREAK"]))):
        x0 = 60 + i * (half + 30)
        _panel(card, (x0, 1070, x0 + half, 1240))
        text = _number(n)
        _centered(draw, x0 + half // 2, 1092, text, _fit(draw, text, "Bold", 80, half - 60), PURPLE if i else PINK)
        _centered(draw, x0 + half // 2, 1190, label, _fit(draw, label, "Medium", 28, half - 50), SOFT)

    footer = _fit(draw, words["FOOTER"], "Medium", 34, W - 220)
    width = draw.textlength(words["FOOTER"], font=footer) / S
    x = (W - width - 46) / 2
    _heart(draw, x + 16, 1290, 17, (255, 255, 255))
    draw.text(((x + 46) * S, 1290 * S), words["FOOTER"], font=footer, fill=(255, 255, 255), anchor="lm")

    out = io.BytesIO()
    card.convert("RGB").resize((W, H), Image.LANCZOS).save(out, "PNG")
    return out.getvalue()


# ---- sending -------------------------------------------------------------------------------------------------

async def opt_out(db, user_id: int) -> None:
    """🙈 No Wrapped for them from next year on."""
    await db.pref_set(user_id, OPT_OUT, "1")


async def send_all(db, prefs, api, recipients, now: float) -> int:
    """Send this year's card to everyone who hasn't had it. Returns how many went out now.

    api.send_card(chat_id, png, caption, buttons). Someone who blocked Pochi is marked done, never retried."""
    year = due_year(now)
    if year is None:
        return 0
    key = SENT_KV.format(year=year)
    done = set(json.loads(await db.kv_get(key) or "[]"))
    sent = 0
    for user_id in dict.fromkeys(recipients):
        if user_id in done:
            continue
        if await db.pref_get(user_id, OPT_OUT) == "1" or (stats := await gather(db, user_id, now)) is None:
            done.add(user_id)
            continue
        persona = await prefs.persona(user_id)
        with M.speaking(persona):
            caption = M.WRAPPED_CAPTION.format(year=year)
            buttons = [[(M.WRAPPED_OPT_OUT, OPT_OUT_BUTTON_DATA)]]
        try:
            await api.send_card(user_id, render(stats, persona), caption, buttons)
            sent += 1
        except Exception:
            log.warning("Wrapped: couldn't send one card (blocked Pochi?)")
        done.add(user_id)
        await db.kv_set(key, json.dumps(sorted(done)))   # after each one: a restart never sends twice
    await db.kv_set(key, json.dumps(sorted(done)))
    return sent


async def recipients(settings, db) -> list[int]:
    """The boss and every invited friend."""
    ids = [settings.admin_id, *sorted(settings.allowed_user_ids or ())]
    ids += [row["user_id"] for row in await db.allowed_list()]
    return [i for i in dict.fromkeys(ids) if i]


async def preview(db, user_id: int, now: float, persona: str) -> tuple[bytes, str] | None:
    """👑 /wrapped: the boss's own card, any day (to see it before Christmas)."""
    stats = await gather(db, user_id, now)
    if stats is None:
        return None
    with M.speaking(persona):
        return render(stats, persona), M.WRAPPED_CAPTION.format(year=stats.year)


async def loop(settings, db, prefs, api, stop, every_s: float = 60) -> None:
    """From Dec 25 at 10 am: send the cards that haven't gone out yet (checked every minute)."""
    import asyncio
    import contextlib
    import time
    while not stop.is_set():
        with contextlib.suppress(asyncio.TimeoutError):
            await asyncio.wait_for(stop.wait(), timeout=every_s)
        now = time.time()
        if due_year(now) is None:
            continue
        try:
            sent = await send_all(db, prefs, api, await recipients(settings, db), now)
            if sent:
                log.info("Wrapped: %d card(s) sent", sent)
        except Exception:
            log.exception("Wrapped failed")
