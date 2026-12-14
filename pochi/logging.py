"""Console logging, with secret redaction and the job ID on every job line.

Two styles (POCHI_LOG_STYLE):
  simple   (default)  21:54:05  INFO   6V0HNZ  Uploading 1 file (3.2 MB) to Telegram...
                      file:line is added only to warnings and errors, where it helps
  detailed (v1 look)  INFO    | 21:54:05 | pipeline.py | 219 | [6V0HNZ] Uploading 1 file ..."""
from __future__ import annotations

import logging
import os
import sys
import zlib
from contextvars import ContextVar
from typing import Iterable
from urllib.parse import quote

from .text.privacy import scrub_links

job_id_var: ContextVar[str] = ContextVar("job_id", default="-")
user_var: ContextVar[str | None] = ContextVar("user", default=None)   # who the current job is for (console color)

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
        record.job_id = job_id_var.get()
        record.user = user_var.get()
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


class _JobPrefix:
    """Detailed (v1) style: the job ID goes in front of the message."""

    def format(self, record: logging.LogRecord) -> str:
        job = getattr(record, "job_id", "-")
        original = record.msg
        if job != "-":
            record.msg = f"[{job}] {record.msg}"
        try:
            return super().format(record)  # type: ignore[misc]
        finally:
            record.msg = original


class DetailedFormatter(_JobPrefix, logging.Formatter):
    pass


_LEVEL = {"DEBUG": "DEBUG", "INFO": "INFO ", "WARNING": "WARN ", "ERROR": "ERROR", "CRITICAL": "ERROR"}
_ANSI = {"DEBUG": "\033[36m", "INFO": "\033[32m", "WARNING": "\033[33m", "ERROR": "\033[31m", "CRITICAL": "\033[1;31m"}
_DIM, _RESET = "\033[2m", "\033[0m"


# One steady color per person (from their name). No red, yellow or green: those mean error, warning, info.
PEOPLE_COLORS = ("\033[36m", "\033[35m", "\033[34m", "\033[96m", "\033[95m", "\033[94m",
                 "\033[38;5;213m", "\033[38;5;141m")   # cyan, magenta, blue, bright ones, pink, lilac


def color_for(name: str) -> str:
    return PEOPLE_COLORS[zlib.crc32(name.encode("utf-8")) % len(PEOPLE_COLORS)]


class SimpleFormatter(logging.Formatter):
    """time  LEVEL  JOBID  message   [file:line on warnings/errors]"""

    def __init__(self, color: bool = False):
        super().__init__(datefmt=DATEFMT)
        self.color = color

    def format(self, record: logging.LogRecord) -> str:
        level = _LEVEL.get(record.levelname, record.levelname[:5].ljust(5))
        job = getattr(record, "job_id", "-")
        job = job if job and job != "-" else " " * 6
        where = f"   [{record.filename}:{record.lineno}]" if record.levelno >= logging.WARNING else ""
        message = record.getMessage()
        if self.color:
            who = getattr(record, "user", None) or user_var.get()
            tint = color_for(who) if who else _DIM
            level = f"{_ANSI.get(record.levelname, '')}{level}{_RESET}"
            job = f"{tint}{job}{_RESET}" if job.strip() else job
            where = f"{_DIM}{where}{_RESET}" if where else ""
            if who and who in message:   # the person's name, in their color
                message = message.replace(who, f"{tint}{who}{_RESET}", 1)
        line = f"{self.formatTime(record, self.datefmt)}  {level}  {job}  {message}{where}"
        if record.exc_info and not record.exc_text:
            record.exc_text = self.formatException(record.exc_info)
        if record.exc_text:
            line += "\n" + record.exc_text
        return line


def make_formatter(color: bool = False, style: str = "detailed") -> logging.Formatter:
    if style == "simple":
        return SimpleFormatter(color=color)
    if color:
        try:
            import colorlog

            class ColorDetailed(_JobPrefix, colorlog.ColoredFormatter):
                pass
            return ColorDetailed(COLOR_FORMAT, datefmt=DATEFMT, log_colors=LOG_COLORS)
        except ImportError:
            pass
    return DetailedFormatter(FORMAT, datefmt=DATEFMT)


def use_color(env, isatty: bool) -> bool:
    """Colors on a terminal, and also under systemd (it sets JOURNAL_STREAM), so `journalctl` shows them.
    POCHI_LOG_COLOR=always / never overrides."""
    choice = (env.get("POCHI_LOG_COLOR") or env.get("VID_DOWN_LOG_COLOR") or "auto").strip().lower()
    if choice in ("always", "yes", "1"):
        return True
    if choice in ("never", "no", "0"):
        return False
    return isatty or bool(env.get("JOURNAL_STREAM"))


def setup_logging(secrets: Iterable[str], level: str = "INFO", style: str = "simple") -> RedactingFilter:
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(make_formatter(color=use_color(os.environ, sys.stdout.isatty()), style=style))
    redactor = RedactingFilter(secrets)
    handler.addFilter(redactor)
    root = logging.getLogger()
    root.handlers[:] = [handler]
    root.setLevel(level)
    for noisy in ("aiogram", "aiohttp", "urllib3", "asyncio"):   # same quieting as v1
        logging.getLogger(noisy).setLevel(logging.WARNING)
    return redactor
