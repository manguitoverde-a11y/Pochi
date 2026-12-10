"""Files arrive as POCHI<JOBID>: nothing in the name points back to the post."""
from pathlib import Path

from vid_down.delivery.naming import pochi_names


def test_one_file():
    assert pochi_names("6V0HNZ", [Path("/w/7311234567890.tg.mp4")]) == [Path("/w/POCHI6V0HNZ.mp4")]


def test_album_is_numbered_and_extensions_stay_lowercase():
    got = pochi_names("6v0hnz", [Path("/w/instagram_C9_01.JPG"), Path("/w/instagram_C9_02.tg.mp4"),
                                 Path("/w/x.trimx.mp4")])
    assert [p.name for p in got] == ["POCHI6V0HNZ-1.jpg", "POCHI6V0HNZ-2.mp4", "POCHI6V0HNZ-3.mp4"]


def test_file_without_extension():
    assert pochi_names("AB12CD", [Path("/w/input")]) == [Path("/w/POCHIAB12CD")]
