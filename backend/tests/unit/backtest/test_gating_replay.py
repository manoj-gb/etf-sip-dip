"""Walk-forward votes gate a backtest day only when they are dated that day."""

from datetime import date
from decimal import Decimal

from app.domain.backtest.gating import votes_for_day
from app.domain.backtest.prices import Bar
from app.domain.backtest.simulator import simulate
from app.domain.money import inr_to_paise
from app.domain.sip.state import Rules, Tier


def _rules() -> Rules:
    return Rules(
        Decimal("0"),
        "per_etf",
        Decimal("0.5"),
        (Tier(Decimal("0"), Decimal("1"), Decimal("0")),),
        None,
        None,
        0,
        inr_to_paise(1),
        120,
        1,
        0,
        Decimal("0.5"),
        Decimal("0.05"),
        False,
        None,
        Decimal("0.45"),
        "majority",
    )


def _bars() -> list[Bar]:
    closes = [100, 101, 90]
    return [
        Bar(date(2024, 1, day), "A", inr_to_paise(close), inr_to_paise(close))
        for day, close in zip((2, 3, 4), closes, strict=True)
    ]


def _run(rows: list[dict]):
    bars = _bars()
    votes = {bar.day: votes_for_day(bar.day, rows, "logreg") for bar in bars}
    return simulate(
        bars,
        (("A", Decimal(1)),),
        _rules(),
        inr_to_paise(10000),
        proxy="close_of_day",
        blend=Decimal("0.5"),
        slippage_bps=0,
        schedule=None,
        votes_by_day=votes,
    )


def test_a_same_day_low_probability_blocks_the_dip_buy() -> None:
    open_path = _run([])
    gated = _run([{"model": "logreg", "as_of": "2024-01-04", "p_up": "0.10", "label": "up"}])
    assert "BUY" in open_path.verdicts
    assert gated.verdicts[-1] == "BLOCKED"
    assert gated.trades == ()


def test_a_later_prediction_does_not_change_an_earlier_day() -> None:
    open_path = _run([])
    leaked = _run([{"model": "logreg", "as_of": "2024-01-05", "p_up": "0.01"}])
    assert leaked.verdicts == open_path.verdicts
    assert len(leaked.trades) == len(open_path.trades)


def test_a_probability_at_the_gate_still_buys() -> None:
    gated = _run([{"model": "logreg", "as_of": date(2024, 1, 4), "p_up": "0.45"}])
    assert gated.verdicts[-1] == "BUY"
