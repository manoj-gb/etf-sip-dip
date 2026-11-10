"""Replay hook. Spec 003 supplies the pure evaluator; foundation checks equality."""

from __future__ import annotations

from collections.abc import Callable


class ReplayMismatch(Exception):
    def __init__(self, actual: object, expected: object) -> None:
        self.actual = actual
        self.expected = expected
        super().__init__("replay mismatch")


class ReplayHarness:
    def __init__(self) -> None:
        self._evaluate: Callable[[dict], object] | None = None

    def register(self, evaluate: Callable[[dict], object]) -> None:
        self._evaluate = evaluate

    def replay(self, snapshot: dict, stored: object) -> object:
        if self._evaluate is None:
            raise RuntimeError("replay evaluator is not registered")
        actual = self._evaluate(snapshot)
        if actual != stored:
            raise ReplayMismatch(actual, stored)
        return actual
