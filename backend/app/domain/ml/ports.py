"""Model port. Adapters fit and predict; the domain does not import them."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Protocol


@dataclass(frozen=True)
class Artifact:
    model_key: str
    payload: bytes | None = None


@dataclass(frozen=True)
class Prediction:
    p_up: float | None
    label: str
    confidence: float | None
    abstain: bool
    meta: dict = field(default_factory=dict)


class ModelPort(Protocol):
    def fit(self, dataset: object) -> Artifact: ...

    async def predict(self, features: dict) -> Prediction: ...
