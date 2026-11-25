"""journald-friendly logging with secret redaction and a per-job ID."""
from __future__ import annotations

import logging
import sys
from contextvars import ContextVar
from typing import Iterable
from urllib.parse import quote

job_id_var: ContextVar[str] = ContextVar("job_id", default="-")

FORMAT = "%(levelname)s %(name)s [job=%(job_id)s] %(message)s"


class RedactingFilter(logging.Filter):
    def __init__(self, secrets: Iterable[str]):
        super().__init__()
        vals = set()
        for s in secrets:
            if s:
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
        for s in self._secrets:
            text = text.replace(s, "[REDACTED]")
        return text

    def filter(self, record: logging.LogRecord) -> bool:
        record.job_id = job_id_var.get()
        try:
            msg = record.getMessage()
        except Exception:
            msg = str(record.msg)
        record.msg = self._clean(msg)
        record.args = None
        if record.exc_info:
            record.exc_text = self._clean(logging.Formatter().formatException(record.exc_info))
            record.exc_info = None
        if record.exc_text:
            record.exc_text = self._clean(record.exc_text)
        return True


def make_formatter() -> logging.Formatter:
    return logging.Formatter(FORMAT)


def setup_logging(secrets: Iterable[str], level: str = "INFO") -> RedactingFilter:
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(make_formatter())
    redactor = RedactingFilter(secrets)
    handler.addFilter(redactor)
    root = logging.getLogger()
    root.handlers[:] = [handler]
    root.setLevel(level)
    for noisy in ("aiogram.event", "aiohttp.access"):
        logging.getLogger(noisy).setLevel(logging.WARNING)
    return redactor
