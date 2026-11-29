"""v1-style logging (LEVEL | time | file | line | message), colored on a terminal, with secret redaction
and the job ID in front of every job message."""
from __future__ import annotations

import logging
import sys
from contextvars import ContextVar
from typing import Iterable
from urllib.parse import quote

from .text.privacy import scrub_links

job_id_var: ContextVar[str] = ContextVar("job_id", default="-")

FORMAT = "%(levelname)-8s| %(asctime)s | %(filename)-30s| %(lineno)-3s | %(message)s"
COLOR_FORMAT = "%(log_color)s%(levelname)-8s%(reset)s| %(asctime)s | %(filename)-30s| %(lineno)-3s | %(message)s"
DATEFMT = "%H:%M:%S"
LOG_COLORS = {"DEBUG": "cyan", "INFO": "green", "WARNING": "yellow", "ERROR": "red", "CRITICAL": "bold_red"}


class RedactingFilter(logging.Filter):
    def __init__(self, secrets: Iterable[str]):
        super().__init__()
        vals = set()
        for s in secrets:
            if s and len(s) >= 6:   # a tiny "secret" would shred ordinary words in every line
                vals.add(s)
                vals.add(quote(s, safe=""))
        self._secrets = sorted(vals, key=len, reverse=True)

    def add(self, secrets: Iterable[str]) -> None:
        vals = set(self._secrets)
        for s in secrets:
            if s and len(s) >= 6:
                vals.add(s)
                vals.add(quote(s, safe=""))
        self._secrets = sorted(vals, key=len, reverse=True)

    def _clean(self, text: str) -> str:
        text = scrub_links(text)   # sites only, never the links people send
        for s in self._secrets:
            text = text.replace(s, "[REDACTED]")
        return text

    def filter(self, record: logging.LogRecord) -> bool:
        job = job_id_var.get()
        record.job_id = job
        try:
            msg = record.getMessage()
        except Exception:
            msg = str(record.msg)
        if job != "-" and not getattr(record, "_job_tagged", False):
            msg = f"[{job}] {msg}"
            record._job_tagged = True
        record.msg = self._clean(msg)
        record.args = None
        if record.exc_info:
            record.exc_text = self._clean(logging.Formatter().formatException(record.exc_info))
            record.exc_info = None
        if record.exc_text:
            record.exc_text = self._clean(record.exc_text)
        return True


def make_formatter(color: bool = False) -> logging.Formatter:
    if color:
        try:
            import colorlog
            return colorlog.ColoredFormatter(COLOR_FORMAT, datefmt=DATEFMT, log_colors=LOG_COLORS)
        except ImportError:
            pass
    return logging.Formatter(FORMAT, datefmt=DATEFMT)


def setup_logging(secrets: Iterable[str], level: str = "INFO") -> RedactingFilter:
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(make_formatter(color=sys.stdout.isatty()))
    redactor = RedactingFilter(secrets)
    handler.addFilter(redactor)
    root = logging.getLogger()
    root.handlers[:] = [handler]
    root.setLevel(level)
    for noisy in ("aiogram", "aiohttp", "urllib3", "asyncio"):   # same quieting as v1
        logging.getLogger(noisy).setLevel(logging.WARNING)
    return redactor
