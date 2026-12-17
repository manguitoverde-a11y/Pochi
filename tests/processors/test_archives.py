"""📦 Archives from torrents: unpacked on the Pi so the videos inside can be sent (zip always; rar/7z with 7-Zip)."""
import zipfile
from pathlib import Path

import pytest

from pochi.processors import archives as A

pytestmark = pytest.mark.anyio


def make_zip(path: Path, members: dict) -> Path:
    with zipfile.ZipFile(path, "w") as z:
        for name, data in members.items():
            z.writestr(name, data)
    return path


def test_which_files_are_archives():
    assert all(A.is_archive(Path(n)) for n in ("a.zip", "b.RAR", "c.7z"))
    assert not A.is_archive(Path("d.mkv")) and not A.is_archive(Path("e.tar.gz"))


async def test_a_zip_comes_out_flat_and_safe(tmp_path):
    z = make_zip(tmp_path / "pack.zip", {"Show/S01E01.mkv": b"v1", "Show/S01E01.en.srt": b"s",
                                          "../../evil.mp4": b"x", "Show/": b""})
    got = await A.unpack(z, tmp_path / "out", max_total=1000)
    names = sorted(n.as_posix() for _, n in got)
    assert names == ["Show/S01E01.en.srt", "Show/S01E01.mkv", "evil.mp4"]       # where they came from
    for path, _ in got:
        assert path.parent == tmp_path / "out" and path.exists()                # nothing escapes the folder
    assert not (tmp_path.parent / "evil.mp4").exists()


async def test_too_big_inside_is_left_packed(tmp_path):
    z = make_zip(tmp_path / "bomb.zip", {"a.mkv": b"0" * 5000})
    assert await A.unpack(z, tmp_path / "out", max_total=1000) is None
    assert not (tmp_path / "out").exists() or not any((tmp_path / "out").iterdir())


async def test_a_broken_zip_is_left_alone(tmp_path):
    bad = tmp_path / "bad.zip"
    bad.write_bytes(b"not a zip")
    assert await A.unpack(bad, tmp_path / "out", max_total=1000) is None


async def test_rar_and_7z_need_7zip(tmp_path, monkeypatch, caplog):
    import logging
    monkeypatch.setattr(A, "seven_zip", lambda: None)
    r = tmp_path / "pack.rar"
    r.write_bytes(b"Rar!")
    with caplog.at_level(logging.INFO, logger="pochi.processors.archives"):
        assert await A.unpack(r, tmp_path / "out", max_total=1000) is None
    assert "sudo apt install 7zip" in caplog.text


def test_7zip_listing_is_read():
    listing = """Path = pack.7z
Type = 7z

Path = Show
Size = 0
Attributes = D

Path = Show/E1.mkv
Size = 300
Attributes = A

Path = Show/E1.srt
Size = 20
Attributes = A
"""
    assert A.parse_7z_list(listing) == [("Show/E1.mkv", 300), ("Show/E1.srt", 20)]
