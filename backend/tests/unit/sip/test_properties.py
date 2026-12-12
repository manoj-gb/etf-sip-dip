from decimal import Decimal

from hypothesis import given, settings
from hypothesis import strategies as st

from app.domain.ledger.cash import Books, accrue_quota, books_balance, charge, deploy, refund
from app.domain.money import inr_to_paise
from app.domain.sip.evaluate_day import evaluate_day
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
        1,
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


def _leg(symbol: str, weight: str, price: int, previous: int) -> Leg:
    return Leg(symbol, Decimal(weight), Decimal("0"), Decimal("1"), price, 0, previous)


@given(
    drops=st.lists(st.integers(min_value=-3, max_value=4), min_size=4, max_size=12),
    budget_inr=st.integers(min_value=20000, max_value=80000),
)
@settings(max_examples=30)
def test_a_month_never_deploys_more_than_its_budget_and_carry_stays_non_negative(drops, budget_inr) -> None:
    budget = inr_to_paise(budget_inr)
    rules = _rules()
    carry: tuple[tuple[str, int], ...] = ()
    accrued = 0
    deployed = 0
    price = {"A": 10_000, "B": 8_000, "C": 12_000}
    remaining = len(drops)
    for drop in drops:
        previous = dict(price)
        for symbol in price:
            price[symbol] = max(100, previous[symbol] * (100 - drop) // 100)
        legs = (
            _leg("A", "0.4", price["A"], previous["A"]),
            _leg("B", "0.3", price["B"], previous["B"]),
            _leg("C", "0.3", price["C"], previous["C"]),
        )
        result = evaluate_day(DayInput(legs, carry, budget, deployed, accrued, remaining, rules))
        again = evaluate_day(DayInput(legs, carry, budget, deployed, accrued, remaining, rules))
        assert result == again
        assert all(amount >= 0 for _key, amount in result.carry_after)
        deployed += result.spent_paise
        assert deployed <= budget
        carry = result.carry_after
        accrued = result.accrued_paise
        remaining -= 1


@given(
    steps=st.lists(
        st.tuples(
            st.sampled_from(["quota", "deploy", "refund", "charge"]),
            st.integers(min_value=1, max_value=5000),
        ),
        min_size=1,
        max_size=20,
    )
)
@settings(max_examples=25)
def test_random_ledger_sequences_keep_the_cash_invariant(steps) -> None:
    state = Books((), 0)
    for index, (kind, amount) in enumerate(steps):
        ref = str(index)
        if kind == "quota":
            state = accrue_quota(state, amount, ref)
        elif kind == "deploy" and amount <= state.carry_paise:
            state = deploy(state, amount, ref)
        elif kind == "refund":
            state = refund(state, amount, ref)
        elif kind == "charge":
            state = charge(state, amount, ref)
        assert state.carry_paise >= 0
        assert books_balance(state.entries, state.carry_paise)
