"""Per-job scratch folders: RAM (tmpfs) first, overflow dir when needed."""
from __future__ import annotations

import logging
import shutil
from pathlib import Path

log = logging.getLogger(__name__)


class Scratch:
    def __init__(self, ram_root: Path, overflow_root: Path, margin_bytes: int):
        self.ram_root, self.overflow_root, self.margin = Path(ram_root), Path(overflow_root), margin_bytes

    def ram_free(self) -> int:
        try:
            return shutil.disk_usage(self.ram_root).free
        except OSError:
            return 0

    def job_dir(self, job_id: str, *, expected_size: int | None = None, force_overflow: bool = False) -> Path:
        use_ram = not force_overflow and self.ram_root.is_dir()
        if use_ram and expected_size is not None and expected_size > self.ram_free() - self.margin:
            use_ram = False
        if use_ram:
            try:
                return self._make(self.ram_root, job_id)
            except OSError as e:
                log.warning("RAM scratch %s is not writable (%s); using %s. Check the uid/gid in the fstab line.",
                            self.ram_root, e.strerror or e, self.overflow_root)
        return self._make(self.overflow_root, job_id)

    @staticmethod
    def _make(root: Path, job_id: str) -> Path:
        d = root / f"job-{job_id}"
        if d.exists():
            shutil.rmtree(d, ignore_errors=True)
        d.mkdir(parents=True, exist_ok=True)
        return d

    def wipe_leftovers(self) -> int:
        n = 0
        for root in (self.ram_root, self.overflow_root):
            if root.is_dir():
                for d in root.glob("job-*"):
                    shutil.rmtree(d, ignore_errors=True)
                    n += 1
        if n:
            log.info("wiped %d leftover job folders", n)
        return n

    @staticmethod
    def remove(path: Path | None) -> None:
        if path is not None:
            shutil.rmtree(path, ignore_errors=True)
