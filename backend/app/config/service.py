"""Resolve defaults, YAML, and DB overrides. Secrets never enter the snapshot."""

from __future__ import annotations

from pathlib import Path

import yaml
from pydantic import ValidationError

from app.config.layers import deep_merge, dict_diff, load_yaml_dir
from app.config.models import AppConfig
from app.config.validators import ConfigRejected, validate_config
from app.core.redaction import strip_secret_keys
from app.domain.records import ConfigVersion


def _from_validation(exc: ValidationError) -> ConfigRejected:
    errors = []
    for item in exc.errors():
        path = ".".join(str(part) for part in item["loc"]) or "config"
        errors.append({"path": path, "message": item["msg"]})
    return ConfigRejected(errors)


class ConfigService:
    def __init__(self, config_dir: str, repo: object, clock: object, cache: object) -> None:
        self._dir = Path(config_dir)
        self._repo = repo
        self._clock = clock
        self._cache = cache

    def base_layer(self) -> dict:
        defaults = AppConfig().model_dump(mode="json")
        return deep_merge(defaults, load_yaml_dir(self._dir))

    async def version_id(self) -> int:
        latest = await self._repo.latest()
        return latest.id if latest else 0

    async def effective(self) -> AppConfig:
        cached = self._cache.get("effective")
        if isinstance(cached, AppConfig):
            return cached
        cfg = await self._resolve()
        self._cache.ttl_sec = cfg.cache.ttl_config_sec
        self._cache.set("effective", cfg)
        return cfg

    async def _resolve(self) -> AppConfig:
        latest = await self._repo.latest()
        override = latest.snapshot if latest else {}
        return self._validate_merged(deep_merge(self.base_layer(), override))

    def _validate_merged(self, merged: dict) -> AppConfig:
        try:
            cfg = AppConfig.model_validate(merged)
        except ValidationError as exc:
            raise _from_validation(exc) from exc
        validate_config(cfg)
        return cfg

    async def save(
        self, changes: dict, *, actor: str, reason: str | None, dry_run: bool = False
    ) -> ConfigVersion:
        cleaned = strip_secret_keys(changes)
        assert isinstance(cleaned, dict)
        latest = await self._repo.latest()
        current = latest.snapshot if latest else {}
        proposed = deep_merge(current, cleaned)
        self._validate_merged(deep_merge(self.base_layer(), proposed))
        diff = dict_diff(current, proposed)
        if dry_run:
            return ConfigVersion(
                id=0,
                created_at=self._clock.now_utc(),
                actor=actor,
                snapshot=proposed,
                diff=diff,
                reason=reason,
                rolled_back_from=None,
            )
        saved = await self._repo.add(
            actor=actor,
            snapshot=proposed,
            diff=diff,
            reason=reason,
            rolled_back_from=None,
            created_at=self._clock.now_utc(),
        )
        self._cache.invalidate("effective")
        return saved

    async def rollback(self, version_id: int, *, actor: str) -> ConfigVersion:
        target = await self._repo.get(version_id)
        if target is None:
            raise KeyError(version_id)
        latest = await self._repo.latest()
        current = latest.snapshot if latest else {}
        self._validate_merged(deep_merge(self.base_layer(), target.snapshot))
        saved = await self._repo.add(
            actor=actor,
            snapshot=target.snapshot,
            diff=dict_diff(current, target.snapshot),
            reason=f"rollback to {version_id}",
            rolled_back_from=version_id,
            created_at=self._clock.now_utc(),
        )
        self._cache.invalidate("effective")
        return saved

    async def history(self) -> list[ConfigVersion]:
        return await self._repo.history()

    async def export_yaml(self) -> str:
        cfg = await self.effective()
        payload = strip_secret_keys(cfg.model_dump(mode="json"))
        return yaml.safe_dump(payload, sort_keys=False)

    async def import_yaml(self, text: str, *, actor: str) -> ConfigVersion:
        parsed = yaml.safe_load(text) or {}
        if not isinstance(parsed, dict):
            raise ConfigRejected([{"path": "config", "message": "YAML must be a mapping"}])
        return await self.save(parsed, actor=actor, reason="import", dry_run=False)
