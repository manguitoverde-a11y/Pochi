"""Sent files are named POCHI<JOBID> (POCHI<JOBID>-2 in albums): short, clearly Pochi's, and nothing
in the name points back to the post. The job ID matches the console, so a file can be traced in the logs."""
from __future__ import annotations

from pathlib import Path


def pochi_names(job_id: str, paths: list[Path]) -> list[Path]:
    base = f"POCHI{job_id.upper()}"
    many = len(paths) > 1
    return [p.with_name(f"{base}-{i}{p.suffix.lower()}" if many else f"{base}{p.suffix.lower()}")
            for i, p in enumerate(paths, 1)]
