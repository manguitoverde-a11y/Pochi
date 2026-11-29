from vid_down.bot.info import format_info, format_storage


def test_format_storage_like_v1():
    assert format_storage(512_300_000) == "512.30 MB"
    assert format_storage(4_581_160_000) == "4.58 GB"
    assert format_storage(2_500_000_000_000) == "2.50 TB"


PROFILE = {"first_seen": 1_700_000_000.0, "last_seen": 1_700_090_000.0, "requests": 9, "downloads": 7,
           "videos": 4, "images": 3, "others": 0, "bytes": 4_581_160_000}
SERVICES = {"instagram": (52, 1), "tiktok": (10, 0), "generic": (6, 2), "erome": (5, 0), "youtube": (1, 0),
            "local": (3, 0)}


def test_info_card_has_v1_fields():
    text = format_info(PROFILE, SERVICES, is_admin=False)
    for needle in ("📊 <b>User Statistics</b>", "👤 <b>Account Type:</b> Friend", "🕓 <b>First Seen:</b> ",
                   "🕒 <b>Last Interaction:</b> ", "📦 <b>Total Downloads:</b> 7", "🎞️ <b>Videos Sent:</b> 4",
                   "🖼️ <b>Images Sent:</b> 3", "💾 <b>Total Downloaded:</b> 4.58 GB", "🌟 <b>Top Services:</b>"):
        assert needle in text, needle


def test_top_three_services_groups_other_and_skips_edits():
    text = format_info(PROFILE, SERVICES, is_admin=True)
    lines = [ln.strip() for ln in text.splitlines() if ln.strip().startswith("🔹")]
    assert lines == ["🔹 Instagram: 52", "🔹 Other: 11", "🔹 TikTok: 10"]   # generic + erome → Other
    assert "👤 <b>Account Type:</b> Admin" in text


def test_new_user_card():
    text = format_info(None, {}, is_admin=False)
    assert "📦 <b>Total Downloads:</b> 0" in text and "No services used yet" in text
