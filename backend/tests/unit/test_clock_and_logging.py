import json
from datetime import UTC, datetime
from io import StringIO

import structlog

from app.core.clock import FakeClock
from app.core.logging import configure_logging, get_logger
from app.core.redaction import configure_redaction, redact


def test_fake_clock_reports_ist_date() -> None:
    clock = FakeClock(datetime(2026, 11, 10, 20, 30, tzinfo=UTC))
    assert clock.today_ist().isoformat() == "2026-11-11"
    clock.advance(3600)
    assert clock.now_utc().hour == 21


def test_redaction_removes_secret_keys_and_values() -> None:
    configure_redaction(["password", "token"], ["super-secret"])
    cleaned = redact({"password": "super-secret", "note": "token is super-secret", "ok": 1})
    assert cleaned["password"] == "***"
    assert "super-secret" not in cleaned["note"]
    assert cleaned["ok"] == 1


def test_log_line_is_json_and_redacted(capsys) -> None:
    configure_redaction(["password"], [])
    configure_logging()
    stream = StringIO()
    structlog.configure(
        processors=structlog.get_config()["processors"],
        logger_factory=structlog.PrintLoggerFactory(file=stream),
        wrapper_class=structlog.stdlib.BoundLogger,
        cache_logger_on_first_use=False,
    )
    get_logger("test").info("login", password="hunter2")
    captured = stream.getvalue().strip().splitlines()[-1]
    payload = json.loads(captured)
    assert payload["password"] == "***"
    assert "hunter2" not in captured
    capsys.readouterr()
