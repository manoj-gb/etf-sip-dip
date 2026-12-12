"""Promotion needs a long enough record that beats both baselines and is calibrated."""

from app.domain.ml.promotion import Series, assess, should_demote

_LIMITS = {"metric": "f1", "min_days": 60, "min_samples": 100, "max_calibration_gap": 0.1}


def _card(value: float, *, samples: int = 100, days: int = 60, gap: float | None = 0.02) -> Series:
    return Series(samples=samples, days=days, value=value, calibration_gap=gap)


def _assess(model: Series, baselines: dict[str, Series], **overrides) -> dict:
    settings = {**_LIMITS, **overrides}
    return assess(
        model_key="hgb",
        model=model,
        baselines=baselines,
        metric=settings["metric"],
        min_days=settings["min_days"],
        min_samples=settings["min_samples"],
        max_calibration_gap=settings["max_calibration_gap"],
    )


def test_a_short_record_cannot_be_promoted() -> None:
    evidence = _assess(_card(0.9, samples=4, days=10), {"baseline_always": _card(0.4), "baseline_dip": _card(0.3)})
    assert evidence["eligible"] is False
    assert any("days" in reason for reason in evidence["reasons"])
    assert any("samples" in reason for reason in evidence["reasons"])


def test_the_model_must_beat_both_baselines() -> None:
    evidence = _assess(_card(0.5), {"baseline_always": _card(0.4), "baseline_dip": _card(0.5)})
    assert evidence["eligible"] is False
    assert any("baseline_dip" in reason for reason in evidence["reasons"])


def test_a_better_calibrated_model_is_eligible() -> None:
    evidence = _assess(_card(0.8), {"baseline_always": _card(0.4), "baseline_dip": _card(0.3)})
    assert evidence["eligible"] is True
    assert evidence["calibration_ok"] is True
    assert evidence["reasons"] == []
    assert evidence["model_value"] == 0.8


def test_a_wide_calibration_gap_blocks_promotion() -> None:
    evidence = _assess(_card(0.8, gap=0.4), {"baseline_always": _card(0.4), "baseline_dip": _card(0.3)})
    assert evidence["eligible"] is False
    assert evidence["calibration_ok"] is False


def test_a_lower_brier_score_wins() -> None:
    evidence = _assess(
        _card(0.1),
        {"baseline_always": _card(0.2), "baseline_dip": _card(0.3)},
        metric="brier",
    )
    assert evidence["eligible"] is True
    tied = _assess(
        _card(0.2),
        {"baseline_always": _card(0.2), "baseline_dip": _card(0.3)},
        metric="brier",
    )
    assert tied["eligible"] is False


def test_baselines_are_not_promoted() -> None:
    evidence = assess(
        model_key="baseline_always",
        model=_card(1.0),
        baselines={"baseline_always": _card(1.0), "baseline_dip": _card(0.2)},
        **_LIMITS,
    )
    assert evidence["eligible"] is False
    assert "baselines stay in shadow" in evidence["reasons"]


def test_demotion_waits_for_enough_history() -> None:
    short = _assess(_card(0.1, samples=4, days=10), {"baseline_always": _card(0.4), "baseline_dip": _card(0.3)})
    assert should_demote("gating", short, min_days=60, min_samples=100) is False
    weak = _assess(_card(0.1), {"baseline_always": _card(0.4), "baseline_dip": _card(0.3)})
    assert should_demote("gating", weak, min_days=60, min_samples=100) is True
    assert should_demote("shadow", weak, min_days=60, min_samples=100) is False
    strong = _assess(_card(0.9), {"baseline_always": _card(0.4), "baseline_dip": _card(0.3)})
    assert should_demote("gating", strong, min_days=60, min_samples=100) is False
