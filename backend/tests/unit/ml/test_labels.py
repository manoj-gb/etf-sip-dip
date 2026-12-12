"""Labels look forward from the price we would pay, and stop at the horizon."""

from decimal import Decimal

import pytest

from app.domain.ml.labels import make_labels


def test_up_is_a_forward_return_above_the_threshold() -> None:
    closes = [Decimal("100"), Decimal("110"), Decimal("90"), Decimal("100")]
    buys = [Decimal("100"), Decimal("100"), Decimal("100"), Decimal("100")]
    labels = make_labels(closes, buys, horizon=1, threshold_pct=0)
    assert [item.up for item in labels] == [True, False, False, None]
    assert labels[0].forward_return == Decimal("0.1")
    assert labels[1].forward_return == Decimal("-0.1")
    assert labels[2].forward_return == Decimal("0")
    assert labels[3].forward_return is None
    assert labels[0].label == "up"
    assert labels[2].label == "down"


def test_last_horizon_rows_have_no_label() -> None:
    closes = [Decimal(str(100 + i)) for i in range(6)]
    buys = [Decimal("100")] * 6
    labels = make_labels(closes, buys, horizon=2, threshold_pct=0)
    assert labels[3].up is not None
    assert labels[4].up is None
    assert labels[5].up is None
    assert labels[4].label is None


def test_a_higher_threshold_or_horizon_changes_the_label() -> None:
    closes = [Decimal("100"), Decimal("110"), Decimal("90")]
    buys = [Decimal("100"), Decimal("100"), Decimal("100")]
    loose = make_labels(closes, buys, horizon=1, threshold_pct=5)
    tight = make_labels(closes, buys, horizon=1, threshold_pct=15)
    further = make_labels(closes, buys, horizon=2, threshold_pct=0)
    assert loose[0].up is True
    assert tight[0].up is False
    assert further[0].up is False
    assert further[0].forward_return == Decimal("-0.1")
    flat = make_labels(
        [Decimal("100"), Decimal("105")],
        [Decimal("100"), Decimal("100")],
        horizon=1,
        threshold_pct=5,
    )
    assert flat[0].up is False


def test_multiclass_splits_down_flat_and_up() -> None:
    closes = [Decimal("100"), Decimal("110"), Decimal("90"), Decimal("100")]
    buys = [Decimal("100")] * 4
    labels = make_labels(closes, buys, horizon=1, threshold_pct=5, multiclass=True)
    assert [item.label for item in labels] == ["up", "down", "flat", None]
    assert labels[2].up is False


def test_closes_and_buy_prices_must_be_the_same_length() -> None:
    with pytest.raises(ValueError):
        make_labels([Decimal("100")], [Decimal("100"), Decimal("100")], horizon=1, threshold_pct=0)
