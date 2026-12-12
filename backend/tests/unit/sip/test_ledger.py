from datetime import date
from decimal import Decimal

from app.domain.ledger.cash import Books, accrue_quota, books_balance, charge, deploy, refund, rollover
from app.domain.ledger.holdings import holding_for
from app.domain.ledger.lots import open_lot, sell_fifo
from app.domain.ledger.xirr import xirr
from app.domain.money import inr_to_paise


def test_cash_invariant_holds_after_each_post() -> None:
    state = Books((), 0)
    state = accrue_quota(state, inr_to_paise(2000), "q1")
    state = accrue_quota(state, inr_to_paise(2000), "q2")
    state = deploy(state, inr_to_paise(3000), "d1")
    state = charge(state, 4746, "c1")
    state = refund(state, inr_to_paise(500), "r1")
    assert state.carry_paise == inr_to_paise(1500)
    assert books_balance(state.entries, state.carry_paise)
    state = rollover(state, "m1")
    assert state.carry_paise == 0
    assert books_balance(state.entries, state.carry_paise)


def test_fifo_sells_the_oldest_lot_first() -> None:
    lots = open_lot([], "A", 10, 100, date(2026, 1, 1))
    lots = open_lot(lots, "A", 5, 200, date(2026, 2, 1))
    kept, consumed = sell_fifo(lots, "A", 12)
    assert [lot.cost_price_paise for lot in consumed] == [100, 200]
    assert consumed[0].remaining_qty == 10
    assert consumed[1].remaining_qty == 2
    assert sum(lot.remaining_qty for lot in kept) == 3
    assert kept[0].cost_price_paise == 200


def test_holding_marks_open_lots() -> None:
    lots = open_lot([], "A", 10, inr_to_paise(100), date(2026, 1, 1))
    view = holding_for(lots, "A", inr_to_paise(110))
    assert view.qty == 10
    assert view.invested_paise == inr_to_paise(1000)
    assert view.unrealised_paise == inr_to_paise(100)


def test_xirr_is_ten_percent_when_value_grows_ten_percent_in_a_year() -> None:
    rate = xirr(
        [
            (date(2025, 1, 1), -inr_to_paise(10000)),
            (date(2026, 1, 1), inr_to_paise(11000)),
        ]
    )
    assert rate is not None
    assert abs(rate - Decimal("0.1")) < Decimal("0.001")
