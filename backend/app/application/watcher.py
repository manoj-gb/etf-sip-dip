"""Poll config version and re-register schedules. The interval is config."""

from __future__ import annotations

from collections.abc import Awaitable, Callable


async def watch_config(
    config_service: object,
    apply: Callable[[object], None],
    sleep: Callable[[float], Awaitable[None]],
    iterations: int,
) -> None:
    seen = await config_service.version_id()
    apply(await config_service.effective())
    for _ in range(iterations):
        current_cfg = await config_service.effective()
        await sleep(current_cfg.schedule.config_poll_sec)
        current = await config_service.version_id()
        if current != seen:
            seen = current
            apply(await config_service.effective())
