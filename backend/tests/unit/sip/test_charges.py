from app.domain.costs.charges import charges
from app.domain.costs.schedule import schedule_for
from app.domain.money import inr_to_paise


def test_dhan_buy_on_40000_matches_the_statutory_schedule() -> None:
    bill = charges("buy", inr_to_paise(40000), schedule_for("dhan"))
    assert bill.brokerage_paise == 0
    assert bill.stt_paise == 4000
    assert bill.stamp_paise == 600
    assert bill.exchange_paise == 120
    assert bill.sebi_paise == 4
    assert bill.gst_paise == 22
    assert bill.dp_paise == 0
    assert bill.total_paise == 4746


def test_dhan_sell_adds_the_dp_charge() -> None:
    bill = charges("sell", inr_to_paise(40000), schedule_for("dhan"))
    assert bill.stamp_paise == 0
    assert bill.dp_paise == 1475
    assert bill.total_paise == 5621


def test_groww_brokerage_is_the_lower_of_percent_and_flat_then_the_minimum() -> None:
    small = charges("buy", inr_to_paise(1000), schedule_for("groww"))
    assert small.brokerage_paise == 500
    larger = charges("buy", inr_to_paise(10000), schedule_for("groww"))
    assert larger.brokerage_paise == 1000
