"""Shared engine helpers: output collection and failure classification."""
from __future__ import annotations

import json
import logging
from dataclasses import dataclass, field
from pathlib import Path

from ..core.errors import NotFound, ToolFailed, Unsupported, UserFacingError
from ..core.models import kind_for_path
from .runner import RunResult

log = logging.getLogger(__name__)


class DiskFull(Exception):
    """Scratch space ran out. Internal: the pipeline retries on overflow storage."""


@dataclass
class EngineOutput:
    files: list[Path]
    info: list[dict] = field(default_factory=list)
    stderr: str = ""


def collect_output(outdir: Path) -> tuple[list[Path], list[dict]]:
    files, info = [], []
    for p in sorted(Path(outdir).rglob("*")):
        if not p.is_file():
            continue
        if p.suffix.lower() == ".json":
            try:
                data = json.loads(p.read_text(encoding="utf-8", errors="replace"))
                if isinstance(data, dict):
                    info.append(data)
            except ValueError:
                pass
        elif kind_for_path(p) is not None and p.stat().st_size > 0:
            files.append(p)
    return files, info


_UNSUPPORTED = ("unsupported url", "no suitable extractor")
_NOT_FOUND = ("private", "unavailable", "not found", "404", "has been removed", "no video formats",
              "not available in your country", "geo restrict", "geo-restrict", "does not exist",
              "no video could be found", "deleted")
_NETWORK = ("timed out", "connection reset", "temporary failure in name resolution", "network is unreachable",
            "http error 5", "connection refused", "remote end closed", "connection aborted", "eof occurred")
_DISK = ("no space left on device", "errno 28")


def classify_failure(tool: str, result: RunResult) -> Exception:
    text = result.text.lower()
    tail = result.tail()
    if any(s in text for s in _DISK):
        return DiskFull(tail)
    if any(s in text for s in _UNSUPPORTED):
        return Unsupported(tail)
    if any(s in text for s in _NOT_FOUND):
        return NotFound(tail)
    if any(s in text for s in _NETWORK):
        return ToolFailed(tool, tail, network=True)
    return ToolFailed(tool, tail)


def finish(tool: str, result: RunResult, outdir: Path) -> EngineOutput:
    """Turn a finished run into EngineOutput or raise the right error."""
    if result.returncode != 0:
        raise classify_failure(tool, result)
    files, info = collect_output(outdir)
    if not files:
        raise NotFound(f"{tool} produced no media")
    return EngineOutput(files, info, result.stderr)


__all__ = ["DiskFull", "EngineOutput", "collect_output", "classify_failure", "finish", "UserFacingError"]
