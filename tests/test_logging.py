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


SIMPLE = re.compile(r"^\d\d:\d\d:\d\d  (INFO |WARN |ERROR|DEBUG)  (.{6})  (.*)$")


def _simple(msg, level=logging.INFO, job=None):
    rec = logging.LogRecord("t", level, __file__, 12, msg, (), None)
    tok = job_id_var.set(job) if job else None
    try:
        RedactingFilter([]).filter(rec)
        return make_formatter(color=False, style="simple").format(rec)
    finally:
        if tok:
            job_id_var.reset(tok)


def test_simple_layout_time_level_job_message():
    m = SIMPLE.match(_simple("hello", job="ABC123"))
    assert m and m.group(1) == "INFO " and m.group(2) == "ABC123" and m.group(3) == "hello"


def test_simple_layout_without_a_job_keeps_columns_aligned():
    m = SIMPLE.match(_simple("Bot online"))
    assert m and m.group(2) == "      " and m.group(3) == "Bot online"


def test_simple_layout_shows_file_and_line_only_for_problems():
    assert "[test_logging.py:12]" not in _simple("fine")
    line = _simple("oops", level=logging.WARNING, job="ABC123")
    assert line.endswith("oops   [test_logging.py:12]") and "WARN " in line


def test_colors_when_watching_a_terminal_or_the_systemd_journal():
    from vid_down.logging import use_color
    assert use_color({}, isatty=True)
    assert not use_color({}, isatty=False)
    assert use_color({"JOURNAL_STREAM": "8:12345"}, isatty=False)        # running as a systemd service
    assert use_color({"VID_DOWN_LOG_COLOR": "always"}, isatty=False)
    assert not use_color({"VID_DOWN_LOG_COLOR": "never", "JOURNAL_STREAM": "8:1"}, isatty=True)


def test_each_person_has_their_own_steady_color():
    from vid_down.logging import PEOPLE_COLORS, color_for
    assert color_for("Pedro") == color_for("Pedro") and color_for("Pedro") in PEOPLE_COLORS
    assert len({color_for(n) for n in ("Pedro", "Ana", "Mango", "Beto", "Caro", "Dani")}) >= 3
    assert all(c not in ("\033[31m", "\033[33m", "\033[32m", "\033[92m") for c in PEOPLE_COLORS)   # not level colors


def test_job_lines_and_the_name_take_the_persons_color():
    import logging
    from vid_down.logging import color_for, job_id_var, make_formatter, user_var
    f = make_formatter(color=True, style="simple")
    t1, t2 = job_id_var.set("ABC123"), user_var.set("Pedro")
    try:
        r = logging.LogRecord("x", logging.INFO, "p.py", 1, "==> New job: 4chan link from Pedro", None, None)
        r.job_id = "ABC123"
        line = f.format(r)
    finally:
        job_id_var.reset(t1); user_var.reset(t2)
    c = color_for("Pedro")
    assert f"{c}ABC123" in line and f"{c}Pedro" in line
    plain = make_formatter(color=False, style="simple").format(r)
    assert "\033[" not in plain
