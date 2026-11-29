"""Pure helpers of the aiogram adapter that don't need aiogram installed."""
from vid_down.core.errors import TooLarge
from vid_down.delivery.download_errors import map_download_error


def test_file_is_too_big_maps_to_20mb_message():
    e = map_download_error("Telegram server says - Bad Request: file is too big")
    assert isinstance(e, TooLarge) and "20 MB" in e.user_message


def test_other_errors_not_mapped():
    assert map_download_error("Bad Request: wrong file_id") is None
