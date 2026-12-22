from pochi.bot.info import format_info, format_storage


def test_format_storage_like_v1():
    assert format_storage(512_300_000) == "512.30 MB"
    assert format_storage(4_581_160_000) == "4.58 GB"
    assert format_storage(2_500_000_000_000) == "2.50 TB"


PROFILE = {"first_seen": 1_700_000_000.0, "last_seen": 1_700_090_000.0, "requests": 9, "downloads": 7,
           "videos": 4, "images": 3, "others": 0, "bytes": 4_581_160_000}
SERVICES = {"instagram": (52, 1), "tiktok": (10, 0), "generic": (6, 2), "erome": (5, 0), "youtube": (1, 0),
            "local": (3, 0)}


def test_info_card_is_pochis():
    text = format_info(PROFILE, SERVICES, is_admin=False)
    for needle in ("📊 <b>ur stats</b>", "👤 <b>u're:</b> my bestie", "🕓 <b>we met:</b> Nov 14, 2023",
                   "🕒 <b>last seen:</b> ", "📦 <b>downloads:</b> 7", "🎞️ <b>videos:</b> 4",
                   "🖼️ <b>pics:</b> 3", "💾 <b>all together:</b> 4.58 GB", "🌟 <b>ur faves:</b>"):
        assert needle in text, needle


def test_info_card_for_the_concierge_and_for_someone_else():
    from pochi.text import messages as M
    with M.speaking("normal"):
        text = format_info(PROFILE, SERVICES, is_admin=True)
    assert "📊 <b>Your statistics</b>" in text and "👤 <b>Account:</b> Administrator" in text
    other = format_info(PROFILE, SERVICES, is_admin=False, who="Ana")
    assert "📊 <b>Ana's stats</b>" in other and "<b>they're:</b>" in other


def test_top_three_services_groups_other_and_skips_edits():
    text = format_info(PROFILE, SERVICES, is_admin=True)
    lines = [ln.strip() for ln in text.splitlines() if ln.strip().startswith("🔹")]
    assert lines == ["🔹 Instagram: 52", "🔹 Other: 11", "🔹 TikTok: 10"]   # generic + erome → Other
    assert "👤 <b>u're:</b> the boss 👑" in text


def test_new_user_card():
    text = format_info(None, {}, is_admin=False)
    assert "📦 <b>downloads:</b> 0" in text and "send me a link" in text
