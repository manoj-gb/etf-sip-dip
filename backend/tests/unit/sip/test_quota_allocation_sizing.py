from decimal import Decimal

from app.domain.money import inr_to_paise
from app.domain.sip.allocation import effective_weights, split_by_weight
from app.domain.sip.quota import daily_quota
from app.domain.sip.sizing import size_leg
from app.domain.sip.state import Leg


def test_quota_stays_flat_while_nothing_is_deployed() -> None:
    budget = inr_to_paise(40000)
    accrued = 0
    for day in range(20, 16, -1):
        quota = daily_quota(budget, accrued, day)
        assert quota == inr_to_paise(2000)
        accrued += quota


def test_split_uses_every_paise() -> None:
    shares = split_by_weight(100, [("A", Decimal("0.4")), ("B", Decimal("0.3")), ("C", Decimal("0.3"))])
    assert sum(shares.values()) == 100
    assert shares["A"] == 40


def test_tilt_renormalises_when_every_etf_is_equally_underweight() -> None:
    legs = [
        Leg("A", Decimal("0.4"), Decimal("0.1"), Decimal("0.6"), 100, 0, 100, holding_paise=0),
        Leg("B", Decimal("0.3"), Decimal("0.1"), Decimal("0.6"), 100, 0, 100, holding_paise=0),
        Leg("C", Decimal("0.3"), Decimal("0.1"), Decimal("0.6"), 100, 0, 100, holding_paise=0),
    ]
    weights = effective_weights(legs, Decimal("0.5"), Decimal("0.05"))
    total = sum(weight for _symbol, weight in weights)
    assert total == Decimal(1)
    assert weights[0][1] == Decimal("0.4")


def test_tilt_adds_weight_to_the_underweight_etf() -> None:
    legs = [
        Leg("A", Decimal("0.4"), Decimal("0.1"), Decimal("0.6"), 100, 0, 100, holding_paise=80),
        Leg("B", Decimal("0.3"), Decimal("0.1"), Decimal("0.6"), 100, 0, 100, holding_paise=10),
        Leg("C", Decimal("0.3"), Decimal("0.1"), Decimal("0.6"), 100, 0, 100, holding_paise=10),
    ]
    weights = {symbol: weight for symbol, weight in effective_weights(legs, Decimal("1"), Decimal("0.05"))}
    assert weights["B"] > Decimal("0.3")
    assert weights["A"] < Decimal("0.4")


def test_whole_units_leave_the_remainder_unspent() -> None:
    units, limit, spend = size_leg(inr_to_paise("1050"), inr_to_paise(100), 0, inr_to_paise(500))
    assert units == 10
    assert limit == inr_to_paise(100)
    assert spend == inr_to_paise(1000)


def test_a_leg_below_the_minimum_order_buys_nothing() -> None:
    units, _limit, spend = size_leg(inr_to_paise(400), inr_to_paise(100), 0, inr_to_paise(500))
    assert units == 0
    assert spend == 0
