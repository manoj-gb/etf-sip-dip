from datetime import UTC, datetime

import pytest
from pydantic import ValidationError

from app.adapters.memory.repos import MemoryConfigRepo
from app.config.models import AppConfig
from app.config.service import ConfigService
from app.config.validators import ConfigRejected
from app.core.cache import TTLCache
from app.core.clock import FakeClock


def _service(tmp_path, clock=None) -> tuple[ConfigService, MemoryConfigRepo, FakeClock]:
    clock = clock or FakeClock(datetime(2026, 11, 10, 4, 0, tzinfo=UTC))
    repo = MemoryConfigRepo()
    (tmp_path / "config.yaml").write_text(
        "schedule:\n  decision_window_start: '15:02'\n", encoding="utf-8"
    )
    service = ConfigService(str(tmp_path), repo, clock, TTLCache(10, clock))
    return service, repo, clock


async def test_layers_yaml_then_database(tmp_path) -> None:
    service, _repo, _clock = _service(tmp_path)
    layered = await service.effective()
    assert layered.schedule.decision_window_start.isoformat() == "15:02:00"
    saved = await service.save(
        {"schedule": {"decision_window_start": "15:05"}},
        actor="owner",
        reason="later",
        dry_run=False,
    )
    assert saved.id == 1
    assert (await service.effective()).schedule.decision_window_start.isoformat() == "15:05:00"


async def test_cross_field_rejection_changes_nothing(tmp_path) -> None:
    service, repo, _clock = _service(tmp_path)
    with pytest.raises(ConfigRejected) as caught:
        await service.save(
            {"schedule": {"decision_window_start": "15:25"}},
            actor="owner",
            reason=None,
        )
    assert caught.value.errors[0]["path"] == "schedule.decision_window_start"
    assert repo.rows == []


async def test_dry_run_does_not_persist(tmp_path) -> None:
    service, repo, _clock = _service(tmp_path)
    preview = await service.save(
        {"schedule": {"decision_window_start": "15:05"}},
        actor="owner",
        reason="preview",
        dry_run=True,
    )
    assert preview.id == 0
    assert "schedule.decision_window_start" in preview.diff
    assert repo.rows == []


async def test_rollback_creates_a_new_version_equal_to_the_old_one(tmp_path) -> None:
    service, repo, _clock = _service(tmp_path)
    first = await service.save(
        {"schedule": {"decision_window_start": "15:05"}}, actor="owner", reason="a"
    )
    await service.save({"schedule": {"decision_window_start": "15:06"}}, actor="owner", reason="b")
    rolled = await service.rollback(first.id, actor="owner")
    assert rolled.id == 3
    assert rolled.rolled_back_from == 1
    assert rolled.snapshot == repo.rows[0].snapshot
    assert (await service.effective()).schedule.decision_window_start.isoformat() == "15:05:00"


async def test_export_omits_secret_material(tmp_path) -> None:
    service, _repo, _clock = _service(tmp_path)
    exported = await service.export_yaml()
    assert "test-password" not in exported
    assert "decision_window_start" in exported


def test_model_defaults_are_valid() -> None:
    AppConfig.model_validate(AppConfig().model_dump(mode="json"))


def test_yaml_directory_from_repo_loads() -> None:
    from pathlib import Path

    root = Path(__file__).resolve().parents[4]
    service = ConfigService(
        str(root / "config"),
        MemoryConfigRepo(),
        FakeClock(datetime(2026, 11, 10, tzinfo=UTC)),
        TTLCache(10, FakeClock(datetime(2026, 11, 10, tzinfo=UTC))),
    )
    try:
        AppConfig.model_validate(service.base_layer())
    except ValidationError as exc:
        pytest.fail(str(exc))
