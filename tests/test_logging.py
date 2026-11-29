import logging
import re

from vid_down.logging import RedactingFilter, job_id_var, make_formatter

V1_LINE = re.compile(r"^INFO\s{4}\| \d\d:\d\d:\d\d \| test_logging\.py\s+\| \d+\s* \| (.*)$")


def _format(record_msg, args=(), secrets=("123:SECRET",)):
    rec = logging.LogRecord("t", logging.INFO, __file__, 12, record_msg, args, None)
    RedactingFilter(secrets).filter(rec)
    return make_formatter(color=False).format(rec)


def test_redacts_token_in_message_and_args():
    out = _format("GET https://api/bot123:SECRET/x %s", ("arg 123:SECRET",))
    assert "SECRET" not in out and "[REDACTED]" in out


def test_redacts_url_encoded():
    assert "SECRET" not in _format("tok=123%3ASECRET")


def test_v1_layout_level_time_file_line_message():
    m = V1_LINE.match(_format("hello"))
    assert m and m.group(1) == "hello"


def test_job_id_prefixes_message():
    tok = job_id_var.set("ABC123")
    try:
        assert V1_LINE.match(_format("hello")).group(1) == "[ABC123] hello"
    finally:
        job_id_var.reset(tok)


def test_color_formatter_falls_back_without_colorlog():
    assert isinstance(make_formatter(color=True), logging.Formatter)


def test_tiny_secrets_are_ignored():
    rec = logging.LogRecord("t", logging.INFO, __file__, 12, "Remux check", (), None)
    RedactingFilter(["x", ""]).filter(rec)
    assert rec.getMessage() == "Remux check"
