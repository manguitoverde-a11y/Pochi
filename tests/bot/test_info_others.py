"""The boss can open anyone's /info card: buttons under their own card, or /info name."""
from vid_down.bot.info import find_people, format_info, people, people_buttons

ADMIN = 1


def everyone():
    return people(ADMIN, config_ids={1, 7}, added={42: "Ana López", 43: "Andrés"}, names={7: "Beto"})


def test_people_lists_everyone_but_the_boss_with_names():
    assert everyone() == [(42, "Ana López"), (43, "Andrés"), (7, "Beto")]
    assert people(ADMIN, {9}, {}, {}) == [(9, "9")]      # never talked to the bot: shown by ID


def test_find_by_id_or_name_part_ignoring_case_and_accents():
    p = everyone()
    assert find_people(p, "42") == [(42, "Ana López")]
    assert find_people(p, "beto") == [(7, "Beto")]
    assert find_people(p, "lopez") == [(42, "Ana López")]
    assert find_people(p, "an") == [(42, "Ana López"), (43, "Andrés")]   # several: boss picks a button
    assert find_people(p, "zoe") == []


def test_buttons_two_per_row():
    rows = people_buttons(everyone())
    assert rows == [[("📊 Ana López", "info:42"), ("📊 Andrés", "info:43")], [("📊 Beto", "info:7")]]


def test_card_for_someone_else_has_their_name_escaped():
    text = format_info({"downloads": 3}, {}, False, who="<Ana>")
    assert "Stats for &lt;Ana&gt;" in text and "Friend" in text and "<Ana>" not in text
    assert "User Statistics" in format_info({}, {}, True)          # own card unchanged
