"""Twelve months of decisions stay inside the budget and replay exactly."""

from datetime import date
from decimal import Decimal

from app.domain.money import inr_to_paise
from app.domain.sip.evaluate_day import evaluate_day
from app.domain.sip.snapshot import dump_input, dump_result, replay_value
from app.domain.sip.state import DayInput, Leg, Rules, Tier


def _rules() -> Rules:
    return Rules(
        Decimal("0"),
        "basket_avg",
        Decimal("0.5"),
        (Tier(Decimal("0"), Decimal("1"), Decimal("0")), Tier(Decimal("2"), Decimal("1"), Decimal("0.5"))),
        None,
        None,
        2,
        inr_to_paise(1),
        120,
        1,
        0,
        Decimal(0),
        Decimal("0.05"),
        False,
        None,
        Decimal("0.45"),
        "majority",
    )


def test_twelve_months_replay_and_respect_the_budget() -> None:
    rules = _rules()
    budget = inr_to_paise(40000)
    prices = [10_000, 8_000, 12_000]
    symbols = ("A", "B", "C")
    weights = ("0.4", "0.3", "0.3")
    for month in range(1, 13):
        carry: tuple[tuple[str, int], ...] = ()
        accrued = 0
        deployed = 0
        days = 20
        for day in range(days):
            previous = list(prices)
            drop = -1 if day % 3 else 1
            prices = [max(100, price * (100 - drop) // 100) for price in prices]
            legs = tuple(
                Leg(symbols[index], Decimal(weights[index]), Decimal(0), Decimal(1), prices[index], 0, previous[index])
                for index in range(3)
            )
            day_input = DayInput(legs, carry, budget, deployed, accrued, days - day, rules)
            result = evaluate_day(day_input)
            assert dump_result(result) == replay_value(dump_input(day_input))
            assert all(amount >= 0 for _key, amount in result.carry_after)
            deployed += result.spent_paise
            assert deployed <= budget
            carry = result.carry_after
            accrued = result.accrued_paise
        assert date(2026, month, 1)
