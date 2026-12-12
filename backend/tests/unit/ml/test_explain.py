"""A prediction's explanation ranks the feature that actually moves the score."""

from app.domain.ml.drift import drift_report
from app.domain.ml.explain import permute


def _score(features: dict) -> float:
    return features["signal"] * 2.0 + features["noise"] * 0.01


def test_permutation_ranks_the_feature_that_moves_the_score() -> None:
    ranked = permute(
        {"signal": 1.0, "noise": 4.0},
        _score,
        {"signal": 0.0, "noise": 0.0},
        top_n=2,
    )
    assert [row["feature"] for row in ranked] == ["signal", "noise"]
    assert ranked[0]["contribution"] > ranked[1]["contribution"]
    assert ranked[0]["value"] == 1.0


def test_matching_distributions_are_not_flagged() -> None:
    values = [0.0, 0.2, 0.4, 0.6, 0.8, 1.0]
    flags = drift_report({"level": values}, {"level": list(values)}, bins=4, alert=0.25)
    assert flags == []


def test_a_shifted_distribution_is_flagged() -> None:
    reference = [0.0, 0.2, 0.4, 0.6, 0.8, 1.0]
    current = [5.0, 5.2, 5.4, 5.6, 5.8, 6.0]
    flags = drift_report({"level": reference}, {"level": current}, bins=4, alert=0.25)
    assert len(flags) == 1
    assert flags[0]["feature"] == "level"
    assert flags[0]["psi"] > 0.25
