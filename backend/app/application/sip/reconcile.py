"""Turn broker fills into lots, charges, and cash. Safe to run again."""

from __future__ import annotations

from app.application.sip.books import post_charge, refund_order
from app.application.sip.inputs import charge_for
from app.application.sip.place_orders import execution_broker
from app.domain.sip.stored import StoredFill, StoredLot


async def reconcile_all(container) -> int:
    cfg = await container.config.effective()
    broker = execution_broker(container, cfg)
    count = 0
    for order in await container.sip.list_orders():
        if order.status not in {"filled", "cancelled", "partial"}:
            continue
        if order.status == "partial":
            continue
        if await container.sip.fills_for(order.id):
            continue
        remote = None
        try:
            remote = await broker.get_order(order.client_order_id)
        except NotImplementedError:
            remote = None
        filled_qty = remote.filled_qty if remote is not None else 0
        price = remote.fill_price_paise if remote is not None and remote.fill_price_paise else order.limit_price_paise
        if filled_qty > 0:
            fill = await container.sip.insert_fill(
                StoredFill(0, order.id, filled_qty, price, container.clock.now_utc(), f"{order.client_order_id}:fill")
            )
            bill = charge_for("buy", filled_qty * price, cfg.broker.cost_schedule)
            await container.sip.insert_charge(
                _charge(fill.id, bill, cfg.broker.cost_schedule)
            )
            await post_charge(container.sip, order, fill.id, bill.total_paise, container.clock.now_utc())
            acquired = order.placed_at.date() if order.placed_at else container.clock.today_ist()
            await container.sip.insert_lot(
                StoredLot(0, order.symbol, fill.id, filled_qty, filled_qty, price, acquired)
            )
            await container.notifier.send("fill", f"{order.symbol} filled {filled_qty} at {price} paise")
            count += 1
        actual = filled_qty * price
        await refund_order(container.sip, order, order.spend_paise - actual, container.clock.now_utc())
        if order.status != "filled":
            order.closed_at = container.clock.now_utc()
            await container.sip.save_order(order)
    return count


def _charge(fill_id: int, bill, schedule_name: str):
    from app.domain.sip.stored import StoredCharge

    return StoredCharge(
        fill_id,
        bill.brokerage_paise,
        bill.stt_paise,
        bill.stamp_paise,
        bill.exchange_paise,
        bill.sebi_paise,
        bill.gst_paise,
        bill.dp_paise,
        bill.total_paise,
        schedule_name,
    )
