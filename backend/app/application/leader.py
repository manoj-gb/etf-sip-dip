"""Single leader. A second worker acquires nothing and runs no jobs."""

from __future__ import annotations

from collections.abc import Awaitable, Callable


class MemoryLeaderLock:
    def __init__(self) -> None:
        self.taken = False

    async def try_acquire(self) -> bool:
        if self.taken:
            return False
        self.taken = True
        return True


async def run_if_leader(lock: object, start: Callable[[], Awaitable[None]]) -> bool:
    acquired = await lock.try_acquire()
    if not acquired:
        return False
    await start()
    return True
