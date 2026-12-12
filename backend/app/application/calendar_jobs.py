"""Scheduled calendar work. Called from the worker and the manual-run endpoint."""

from __future__ import annotations


async def run_scheduled(container: object, name: str) -> None:
    if name == "calendar_sync":
        await container.calendar.sync()
