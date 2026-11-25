import logging

from vid_down.logging import RedactingFilter, job_id_var, make_formatter


def _format(record_msg, args=(), secrets=("123:SECRET",)):
    rec = logging.LogRecord("t", logging.INFO, __file__, 1, record_msg, args, None)
    RedactingFilter(secrets).filter(rec)
    return make_formatter().format(rec)


def test_redacts_token_in_message_and_args():
    out = _format("GET https://api/bot123:SECRET/x %s", ("arg 123:SECRET",))
    assert "SECRET" not in out and "[REDACTED]" in out


def test_redacts_url_encoded():
    assert "SECRET" not in _format("tok=123%3ASECRET")


def test_job_id_in_record():
    tok = job_id_var.set("ABC123")
    try:
        assert "[job=ABC123]" in _format("hello")
    finally:
        job_id_var.reset(tok)
