"""Model-lab jobs on the existing schedule keys."""

from __future__ import annotations

from app.application.ml.label_outcomes import label_outcomes
from app.application.ml.promotion import demote_if_needed
from app.application.ml.retrain import retrain


async def run_scheduled(container, name: str) -> int:
    if name == "outcome_labelling":
        labelled = await label_outcomes(container)
        await demote_if_needed(container)
        return labelled
    if name == "retrain":
        return await retrain(container)
    return 0
