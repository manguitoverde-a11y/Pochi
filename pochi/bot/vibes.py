"""🧼 Vibes: three ready-made setups for /settings, so nobody has to understand each switch.

A vibe only sets the link, blur and TikTok-song settings (subtitles, the Concierge, name and milestones stay
as they are). Settings that match no vibe are "custom" (🛠️)."""
from __future__ import annotations

VIBES = {
    "clean": {"link": "delete", "spoiler": "off", "music": False},      # the default
    "collector": {"link": "caption", "spoiler": "off", "music": True},
    "private": {"link": "delete", "spoiler": "always", "music": False},
}


def vibe_of(link: str, spoiler: str, music: bool) -> str:
    for name, v in VIBES.items():
        if (v["link"], v["spoiler"], v["music"]) == (link, spoiler, bool(music)):
            return name
    return "custom"


async def current_vibe(prefs, user_id: int) -> str:
    return vibe_of(await prefs.link_mode(user_id), await prefs.spoiler_mode(user_id),
                   await prefs.get(user_id, "tiktok_music"))


async def apply_vibe(prefs, user_id: int, vibe: str) -> None:
    v = VIBES[vibe]
    await prefs.set_link_mode(user_id, v["link"])
    await prefs.set_spoiler(user_id, v["spoiler"])
    await prefs.set_flag(user_id, "tiktok_music", v["music"])
