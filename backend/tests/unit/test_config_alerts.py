from datetime import UTC, datetime

from app.application.config_alerts import format_config_change_message
from app.domain.records import ConfigVersion


def test_config_change_alert_includes_key_and_value() -> None:
    version = ConfigVersion(
        id=2,
        created_at=datetime(2026, 11, 10, tzinfo=UTC),
        actor="owner",
        snapshot={},
        diff={"schedule.decision_window_start": {"old": "15:00:00", "new": "15:15:00"}},
        reason="test window",
        rolled_back_from=None,
    )
    text = format_config_change_message(version)
    assert "config version 2 by owner" in text
    assert "reason: test window" in text
    assert "schedule.decision_window_start: 15:00:00 -> 15:15:00" in text
