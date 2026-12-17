"""📦 Archives from torrents (.zip, .rar, .7z), unpacked on the Pi so the videos inside can be sent.

Zip needs nothing extra; rar and 7z use 7-Zip if it's installed (sudo apt install 7zip). Everything comes
out flat into one folder with safe names (nothing can land outside it), and an archive that would unpack
to more than the limit, is password-protected or broken is simply left packed."""
from __future__ import annotations

import asyncio
import logging
import re
import shutil
import subprocess
import zipfile
from pathlib import Path, PurePosixPath

log = logging.getLogger(__name__)

EXTS = {".zip", ".rar", ".7z"}
MAX_FILES = 200
NO_PASSWORD = "-pnone"   # a password-protected archive fails right away instead of asking for one


def is_archive(path: Path) -> bool:
    return path.suffix.lower() in EXTS


def seven_zip() -> str | None:
    return shutil.which("7z") or shutil.which("7zz") or shutil.which("7za")


def _safe(i: int, name: str) -> str:
    base = re.sub(r"[^\w.\- ]", "_", PurePosixPath(name.replace("\\", "/")).name)[:80] or "file"
    return f"{i:03d}_{base}"


def _inside(name: str) -> PurePosixPath:
    """Where a member came from, for matching names (never used as a path on disk)."""
    parts = [p for p in name.replace("\\", "/").split("/") if p not in ("", ".", "..")]
    return PurePosixPath(*parts) if parts else PurePosixPath("file")


def parse_7z_list(text: str) -> list[tuple[str, int]]:
    out, cur = [], {}
    for line in text.splitlines() + [""]:
        if not line.strip():
            if "Path" in cur and "Size" in cur and "D" not in cur.get("Attributes", ""):
                out.append((cur["Path"], int(cur["Size"] or 0)))
            cur = {}
            continue
        key, _, value = line.partition(" = ")
        cur[key.strip()] = value.strip()
    return out


def _unzip(archive: Path, outdir: Path, max_total: int):
    try:
        with zipfile.ZipFile(archive) as z:
            members = [m for m in z.infolist() if not m.is_dir()][:MAX_FILES]
            if any(m.flag_bits & 0x1 for m in members):
                log.info("Archive: it has a password, sending it packed")
                return None
            if sum(m.file_size for m in members) > max_total:
                log.info("Archive: too big once unpacked, sending it packed")
                return None
            outdir.mkdir(parents=True, exist_ok=True)
            got = []
            for i, m in enumerate(members, 1):
                dest = outdir / _safe(i, m.filename)
                with z.open(m) as src, open(dest, "wb") as out:
                    shutil.copyfileobj(src, out, 1 << 20)
                got.append((dest, _inside(m.filename)))
            return got
    except (zipfile.BadZipFile, OSError, RuntimeError, ValueError) as e:
        log.info("Archive: couldn't unpack it (%s), sending it packed", type(e).__name__)
        return None


def _un7z(tool: str, archive: Path, outdir: Path, max_total: int):
    try:
        listing = subprocess.run([tool, "l", "-slt", NO_PASSWORD, str(archive)], capture_output=True, text=True,
                                 timeout=120, stdin=subprocess.DEVNULL)
        members = parse_7z_list(listing.stdout.split("----------", 1)[-1])[:MAX_FILES]
        if listing.returncode != 0 or not members:
            log.info("Archive: couldn't read it (or it has a password), sending it packed")
            return None
        if sum(size for _, size in members) > max_total:
            log.info("Archive: too big once unpacked, sending it packed")
            return None
        raw = outdir / "raw"
        raw.mkdir(parents=True, exist_ok=True)
        done = subprocess.run([tool, "x", "-y", NO_PASSWORD, f"-o{raw}", str(archive)],
                              capture_output=True, text=True, timeout=3600, stdin=subprocess.DEVNULL)
        if done.returncode != 0:
            log.info("Archive: 7-Zip couldn't unpack it, sending it packed")
            shutil.rmtree(raw, ignore_errors=True)
            return None
        got = []
        root = raw.resolve()
        for i, (name, _) in enumerate(members, 1):
            src = (raw / _inside(name)).resolve()
            if not src.is_file() or root not in src.parents:   # never anything outside the folder
                continue
            dest = outdir / _safe(i, name)
            src.replace(dest)
            got.append((dest, _inside(name)))
        shutil.rmtree(raw, ignore_errors=True)
        return got
    except (OSError, subprocess.SubprocessError) as e:
        log.info("Archive: couldn't unpack it (%s), sending it packed", type(e).__name__)
        return None


async def unpack(archive: Path, outdir: Path, max_total: int) -> list[tuple[Path, PurePosixPath]] | None:
    """Files inside as (path on the Pi, name inside the archive), or None to send the archive as it is."""
    if archive.suffix.lower() == ".zip":
        return await asyncio.to_thread(_unzip, archive, outdir, max_total)
    tool = seven_zip()
    if tool is None:
        log.info("Archive: rar/7z needs 7-Zip on the Pi (sudo apt install 7zip), sending it packed")
        return None
    return await asyncio.to_thread(_un7z, tool, archive, outdir, max_total)
