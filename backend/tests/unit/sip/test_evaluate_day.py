"""Worked examples E1-E5 from the SIP plan."""

from decimal import Decimal

from app.domain.money import inr_to_paise
from app.domain.sip.evaluate_day import evaluate_day
from app.domain.sip.quota import daily_quota
from app.domain.sip.state import DayInput, Leg, Rules, Tier, Vote

POOL = ""


def _rules(**overrides: object) -> Rules:
    values: dict[str, object] = {
        "min_drop_pct": Decimal("0"),
        "scope": "basket_avg",
        "max_premium_pct": Decimal("0.5"),
        "tiers": (Tier(Decimal("0"), Decimal("1"), Decimal("0")),),
        "max_deploy_paise": None,
        "max_carry_paise": None,
        "force_last_n": 2,
        "min_order_paise": inr_to_paise(500),
        "fresh_sec": 120,
        "min_quotes": 1,
        "limit_offset_bps": 0,
        "tilt": Decimal("0.5"),
        "tolerance": Decimal("0.05"),
        "rollover": False,
        "index_drop_pct": None,
        "gate_min_prob": Decimal("0.45"),
        "gate_vote_rule": "majority",
    }
    values.update(overrides)
    return Rules(**values)  # type: ignore[arg-type]


def _leg(symbol: str, weight: str, ltp: int | str, ref: int | str, **kwargs: object) -> Leg:
    return Leg(
        symbol,
        Decimal(weight),
        Decimal("0.1"),
        Decimal("0.6"),
        inr_to_paise(ltp),
        0,
        inr_to_paise(ref),
        **kwargs,  # type: ignore[arg-type]
    )


def _run(
    days: list[tuple[Leg, ...]],
    *,
    rules: Rules,
    budget: int,
    remaining: int,
    carry: tuple = (),
    accrued: int = 0,
    deployed: int = 0,
):
    results = []
    for legs in days:
        result = evaluate_day(
            DayInput(legs, carry, budget, deployed, accrued, remaining, rules)
        )
        results.append(result)
        carry = result.carry_after
        accrued = result.accrued_paise
        deployed += result.spent_paise
        remaining -= 1
    return results


def test_e1_basket_average_carries_up_days_and_deploys_the_down_day() -> None:
    rules = _rules()
    budget = inr_to_paise(40000)
    up = (
        _leg("A", "0.4", 101, 100),
        _leg("B", "0.3", 81, 80),
        _leg("C", "0.3", 121, 120),
    )
    down = (
        _leg("A", "0.4", 100, "100.81"),
        _leg("B", "0.3", 80, "80.65"),
        _leg("C", "0.3", 120, "120.97"),
    )
    results = _run([up, up, up, down], rules=rules, budget=budget, remaining=20)
    assert [result.verdict for result in results] == ["SKIP", "SKIP", "SKIP", "BUY"]
    assert [dict(result.carry_after)[POOL] for result in results[:3]] == [
        inr_to_paise(2000),
        inr_to_paise(4000),
        inr_to_paise(6000),
    ]
    bought = {order.symbol: order for order in results[3].orders}
    assert bought["A"].qty == 32
    assert bought["B"].qty == 30
    assert bought["C"].qty == 20
    assert results[3].spent_paise == inr_to_paise(8000)
    assert dict(results[3].carry_after)[POOL] == 0


def test_e2_per_etf_deploys_only_the_etf_that_is_down() -> None:
    rules = _rules(scope="per_etf")
    budget = inr_to_paise(40000)
    up = (
        _leg("A", "0.4", 102, 100),
        _leg("B", "0.3", 81, 80),
        _leg("C", "0.3", 121, 120),
    )
    down = (
        _leg("A", "0.4", 100, 101),
        _leg("B", "0.3", 81, 80),
        _leg("C", "0.3", 121, 120),
    )
    results = _run([up, up, up, down], rules=rules, budget=budget, remaining=20)
    last = results[3]
    assert last.verdict == "BUY"
    assert [order.symbol for order in last.orders] == ["A"]
    assert last.orders[0].spend_paise == inr_to_paise(3200)
    carry = dict(last.carry_after)
    assert carry["B"] == inr_to_paise(2400)
    assert carry["C"] == inr_to_paise(2400)
    assert carry["A"] == 0


def test_e3_pulls_forward_half_of_the_unaccrued_budget() -> None:
    rules = _rules(tiers=(Tier(Decimal("2"), Decimal("1"), Decimal("0.5")),))
    budget = inr_to_paise(40000)
    legs = (
        _leg("A", "0.4", 100, "102.35"),
        _leg("B", "0.3", 80, "81.88"),
        _leg("C", "0.3", 120, "122.82"),
    )
    result = evaluate_day(
        DayInput(legs, (), budget, 0, inr_to_paise(18000), 11, rules)
    )
    assert result.verdict == "BUY"
    assert result.spent_paise == inr_to_paise(12000)
    assert result.pull_paise == inr_to_paise(10000)
    assert dict(result.carry_after)[POOL] == 0
    assert result.accrued_paise == inr_to_paise(30000)
    assert daily_quota(budget, result.accrued_paise, 10) == inr_to_paise(1000)


def test_e4_forces_the_carry_out_on_the_last_days_without_a_dip() -> None:
    rules = _rules(force_last_n=2)
    budget = inr_to_paise(11000)
    legs = (
        _leg("A", "0.4", 100, 99),
        _leg("B", "0.3", 90, 89),
        _leg("C", "0.3", 90, 89),
    )
    carry = ((POOL, inr_to_paise(7000)),)
    result = evaluate_day(
        DayInput(legs, carry, budget, 0, inr_to_paise(7000), 2, rules)
    )
    assert result.verdict == "FORCED_BUY"
    assert result.spent_paise == inr_to_paise(9000)
    assert dict(result.carry_after)[POOL] == 0


def test_e5_keeps_the_expensive_premium_share_in_carry() -> None:
    rules = _rules(force_last_n=0)
    legs = (
        _leg("A", "0.4", 100, 101),
        _leg("B", "0.3", 80, 81, premium_pct=Decimal("0.8")),
        _leg("C", "0.3", 120, 121),
    )
    result = evaluate_day(
        DayInput(legs, (), inr_to_paise(8000), 0, 0, 1, rules)
    )
    assert result.verdict == "BUY"
    assert {order.symbol for order in result.orders} == {"A", "C"}
    spent = {order.symbol: order.spend_paise for order in result.orders}
    assert spent["A"] == inr_to_paise(3200)
    assert spent["C"] == inr_to_paise(2400)
    assert dict(result.carry_after)[POOL] == inr_to_paise(2400)
    assert any(reason.code == "PREMIUM_TOO_HIGH" and reason.etf == "B" for reason in result.reasons)


def test_a_missing_quote_skips_the_day_and_still_accrues() -> None:
    rules = _rules(min_quotes=2)
    legs = (
        _leg("A", "0.5", 100, 101),
        Leg("B", Decimal("0.5"), Decimal("0.1"), Decimal("0.6"), None, None, None),
    )
    result = evaluate_day(DayInput(legs, (), inr_to_paise(2000), 0, 0, 1, rules))
    assert result.verdict == "SKIP_DATA"
    assert dict(result.carry_after)[POOL] == inr_to_paise(2000)


def test_gating_blocks_a_dip_but_not_a_forced_day() -> None:
    rules = _rules()
    legs = (_leg("A", "1", 100, 102),)
    votes = (Vote("hgb", "gating", Decimal("0.1")), Vote("xgb", "shadow", Decimal("0.9")))
    blocked = evaluate_day(DayInput(legs, (), inr_to_paise(2000), 0, 0, 10, rules, votes))
    assert blocked.verdict == "BLOCKED"
    assert blocked.orders == ()
    forced = evaluate_day(
        DayInput(legs, (), inr_to_paise(2000), 0, 0, 2, rules, votes)
    )
    assert forced.verdict == "FORCED_BUY"


def test_the_same_input_returns_the_same_result() -> None:
    rules = _rules()
    legs = (_leg("A", "1", 100, 101),)
    first = evaluate_day(DayInput(legs, (), inr_to_paise(1000), 0, 0, 1, rules))
    second = evaluate_day(DayInput(legs, (), inr_to_paise(1000), 0, 0, 1, rules))
    assert first == second
