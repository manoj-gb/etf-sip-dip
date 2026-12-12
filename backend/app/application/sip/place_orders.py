"""Place the orders a decision already reserved. A repeated client order id cannot buy twice."""

from __future__ import annotations

from uuid import uuid4

from app.adapters.broker.dhan import DhanBroker
from app.adapters.broker.guarded import GuardedBroker, OrderBlocked
from app.adapters.broker.paper import PaperBroker
from app.application.sip.books import refund_order
from app.core.ids import client_order_id
from app.domain.ports import OrderRequest
from app.domain.sip.sizing import limit_price
from app.domain.sip.stored import StoredOrder


def execution_broker(container, cfg):
    if cfg.risk.mode == "live" and cfg.broker.active == "dhan":
        return GuardedBroker(DhanBroker(base_url=cfg.broker.dhan_base_url), container.config, container.clock)
    return container.broker


def _paper(broker) -> PaperBroker | None:
    current = broker
    for _ in range(6):
        if isinstance(current, PaperBroker):
            return current
        current = getattr(current, "_inner", None)
        if current is None:
            return None
    return None


def _arm_paper(broker, cfg, decision) -> None:
    paper = _paper(broker)
    if paper is None:
        return
    paper.slippage_bps = cfg.paper.slippage_bps
    paper.partial_fill_prob = cfg.paper.partial_fill_prob
    paper.seed = cfg.paper.seed
    for leg in decision.per_etf:
        if leg.get("ltp_paise") is not None:
            paper.set_quote(leg["symbol"], leg["ltp_paise"])


async def place_for_decision(container, decision) -> list[StoredOrder]:
    existing = await container.sip.orders_for(decision.id)
    if existing:
        return existing
    cfg = await container.config.effective()
    broker = execution_broker(container, cfg)
    _arm_paper(broker, cfg, decision)
    scope = decision.snapshot.get("input", {}).get("rules", {}).get("scope", "basket_avg")
    orders: list[StoredOrder] = []
    for intent in decision.snapshot.get("result", {}).get("orders", []):
        order = StoredOrder(
            id=str(uuid4()),
            decision_id=decision.id,
            plan_id=decision.plan_id,
            symbol=intent["symbol"],
            side="buy",
            qty=intent["qty"],
            limit_price_paise=intent["limit_price_paise"],
            status="created",
            broker=cfg.broker.active,
            client_order_id=client_order_id(decision.id, intent["symbol"], 1),
            attempt=1,
            from_carry_paise=intent["from_carry_paise"],
            pull_paise=intent["pull_paise"],
            spend_paise=intent["spend_paise"],
            carry_bucket=intent["symbol"] if scope == "per_etf" else "",
            product=cfg.execution.product,
            order_type=cfg.execution.order_type,
            placed_at=container.clock.now_utc(),
        )
        await container.sip.insert_order(order)
        orders.append(order)
    for order in orders:
        await _send(container, broker, cfg, order)
    return orders


async def _send(container, broker, cfg, order: StoredOrder) -> None:
    request = OrderRequest(
        order.client_order_id, order.symbol, order.side, order.qty, order.limit_price_paise
    )
    try:
        placed = await broker.place_order(request)
        attempts = cfg.execution.reprice_attempts
        while placed.status == "created" and order.attempt <= attempts:
            order.attempt += 1
            bumped = max(
                placed.limit_price_paise,
                limit_price(placed.limit_price_paise, cfg.execution.limit_offset_bps),
            )
            quote = _paper(broker)
            if quote is not None and order.symbol in quote._quotes:
                bumped = max(bumped, limit_price(quote._quotes[order.symbol], cfg.paper.slippage_bps))
            placed = await broker.modify_order(order.client_order_id, bumped)
        order.status = placed.status
        order.limit_price_paise = placed.limit_price_paise
    except OrderBlocked:
        order.status = "rejected"
    except NotImplementedError:
        order.status = "rejected"
    await container.sip.save_order(order)
    await container.audit.write(
        actor="system",
        event_type="sip.order",
        entity_type="order",
        entity_id=order.id,
        payload={"status": order.status, "symbol": order.symbol, "qty": order.qty},
        config_version=None,
    )
    await container.notifier.send("order", f"{order.symbol} {order.status} qty {order.qty}")
    if order.status == "rejected":
        await refund_order(container.sip, order, order.spend_paise, container.clock.now_utc())


async def cancel_open(container) -> int:
    cfg = await container.config.effective()
    if not cfg.execution.cancel_unfilled_at_cutoff:
        return 0
    broker = execution_broker(container, cfg)
    count = 0
    for order in await container.sip.open_orders():
        try:
            await broker.cancel_order(order.client_order_id)
        except (KeyError, NotImplementedError, OrderBlocked):
            pass
        order.status = "cancelled"
        order.closed_at = container.clock.now_utc()
        await container.sip.save_order(order)
        count += 1
    return count
