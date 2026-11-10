"""JSON logs with a correlation id and secret redaction."""

from __future__ import annotations

import logging
from uuid import UUID

import structlog

from app.core.redaction import redact


def _redact_processor(_logger: object, _method: str, event_dict: dict) -> dict:
    cleaned = redact(event_dict)
    assert isinstance(cleaned, dict)
    return cleaned


def configure_logging() -> None:
    logging.basicConfig(format="%(message)s", level=logging.INFO, force=True)
    structlog.configure(
        processors=[
            structlog.contextvars.merge_contextvars,
            structlog.processors.add_log_level,
            structlog.processors.TimeStamper(fmt="iso", utc=True),
            _redact_processor,
            structlog.processors.JSONRenderer(),
        ],
        wrapper_class=structlog.stdlib.BoundLogger,
        logger_factory=structlog.stdlib.LoggerFactory(),
        cache_logger_on_first_use=False,
    )


def bind_correlation(correlation_id: UUID | str) -> None:
    structlog.contextvars.bind_contextvars(correlation_id=str(correlation_id))


def clear_correlation() -> None:
    structlog.contextvars.clear_contextvars()


def get_logger(name: str) -> structlog.stdlib.BoundLogger:
    return structlog.get_logger(name)
