"""Postgres SIP ledger. Shapes match the in-memory repository."""

from __future__ import annotations

import json
from datetime import UTC, date, datetime
from decimal import Decimal

from sqlalchemy import text

from app.domain.sip.stored import (
    Allocation,
    MonthState,
    Plan,
    StoredCash,
    StoredCharge,
    StoredDecision,
    StoredFill,
    StoredLot,
    StoredOrder,
)


def _json(value: object):
    if value is None:
        return None
    if isinstance(value, str):
        return json.loads(value)
    return value


def _alloc_tuple(rows: list[dict]) -> tuple[Allocation, ...]:
    return tuple(
        Allocation(
            item["symbol"],
            Decimal(str(item["target_weight"])),
            Decimal(str(item["min_weight"])),
            Decimal(str(item["max_weight"])),
        )
        for item in rows
    )


def _dump_allocs(items: tuple[Allocation, ...] | None) -> str | None:
    if items is None:
        return None
    return json.dumps(
        [
            {
                "symbol": item.symbol,
                "target_weight": format(item.target_weight, "f"),
                "min_weight": format(item.min_weight, "f"),
                "max_weight": format(item.max_weight, "f"),
            }
            for item in items
        ]
    )


class PgSipRepo:
    def __init__(self, session_factory: object) -> None:
        self._sf = session_factory

    async def _ids(self, session) -> dict[str, int]:
        rows = await session.execute(text("SELECT symbol, id FROM etfs"))
        return {symbol: etf_id for symbol, etf_id in rows}

    async def list_plans(self) -> list[Plan]:
        async with self._sf() as session:
            rows = (await session.execute(text("SELECT id FROM sip_plans ORDER BY id"))).all()
            return [await self._plan(session, row[0]) for row in rows]

    async def get_plan(self, plan_id: int) -> Plan | None:
        async with self._sf() as session:
            found = (await session.execute(text("SELECT id FROM sip_plans WHERE id = :id"), {"id": plan_id})).first()
            if found is None:
                return None
            return await self._plan(session, plan_id)

    async def _plan(self, session, plan_id: int) -> Plan:
        row = (await session.execute(text("SELECT * FROM sip_plans WHERE id = :id"), {"id": plan_id})).mappings().one()
        ids = {etf_id: symbol for symbol, etf_id in (await self._ids(session)).items()}
        alloc_rows = (
            await session.execute(
                text("SELECT etf_id, target_weight, min_weight, max_weight FROM plan_allocations WHERE plan_id = :id"),
                {"id": plan_id},
            )
        ).all()
        allocations = tuple(
            Allocation(ids[item[0]], Decimal(str(item[1])), Decimal(str(item[2])), Decimal(str(item[3])))
            for item in alloc_rows
        )
        pending = _json(row["pending_allocations"])
        return Plan(
            row["id"],
            row["name"],
            row["status"],
            row["monthly_budget_paise"],
            row["start_date"],
            row["end_date"],
            row["config_version"],
            row["created_at"],
            allocations,
            row["pending_budget_paise"],
            None if pending is None else _alloc_tuple(pending),
            row["pending_effective"],
        )

    async def insert_plan(self, plan: Plan) -> Plan:
        async with self._sf() as session:
            ids = await self._ids(session)
            plan_id = (
                await session.execute(
                    text(
                        """
                        INSERT INTO sip_plans (
                            name, status, monthly_budget_paise, start_date, end_date, config_version, created_at
                        ) VALUES (
                            :name, :status, :budget, :start_date, :end_date, :config_version, :created_at
                        ) RETURNING id
                        """
                    ),
                    {
                        "name": plan.name,
                        "status": plan.status,
                        "budget": plan.monthly_budget_paise,
                        "start_date": plan.start_date,
                        "end_date": plan.end_date,
                        "config_version": plan.config_version,
                        "created_at": plan.created_at,
                    },
                )
            ).scalar_one()
            for item in plan.allocations:
                await session.execute(
                    text(
                        """
                        INSERT INTO plan_allocations (plan_id, etf_id, target_weight, min_weight, max_weight)
                        VALUES (:plan_id, :etf_id, :target, :min_weight, :max_weight)
                        """
                    ),
                    {
                        "plan_id": plan_id,
                        "etf_id": ids[item.symbol],
                        "target": item.target_weight,
                        "min_weight": item.min_weight,
                        "max_weight": item.max_weight,
                    },
                )
            await session.commit()
        plan.id = plan_id
        return plan

    async def save_plan(self, plan: Plan) -> None:
        async with self._sf() as session:
            ids = await self._ids(session)
            await session.execute(
                text(
                    """
                    UPDATE sip_plans SET
                        name = :name,
                        status = :status,
                        monthly_budget_paise = :budget,
                        pending_budget_paise = :pending_budget,
                        pending_allocations = CAST(:pending AS jsonb),
                        pending_effective = :pending_effective
                    WHERE id = :id
                    """
                ),
                {
                    "id": plan.id,
                    "name": plan.name,
                    "status": plan.status,
                    "budget": plan.monthly_budget_paise,
                    "pending_budget": plan.pending_budget_paise,
                    "pending": _dump_allocs(plan.pending_allocations),
                    "pending_effective": plan.pending_effective,
                },
            )
            await session.execute(text("DELETE FROM plan_allocations WHERE plan_id = :id"), {"id": plan.id})
            for item in plan.allocations:
                await session.execute(
                    text(
                        """
                        INSERT INTO plan_allocations (plan_id, etf_id, target_weight, min_weight, max_weight)
                        VALUES (:plan_id, :etf_id, :target, :min_weight, :max_weight)
                        """
                    ),
                    {
                        "plan_id": plan.id,
                        "etf_id": ids[item.symbol],
                        "target": item.target_weight,
                        "min_weight": item.min_weight,
                        "max_weight": item.max_weight,
                    },
                )
            await session.commit()

    async def carry_of(self, plan_id: int) -> dict[str, int]:
        async with self._sf() as session:
            ids = {etf_id: symbol for symbol, etf_id in (await self._ids(session)).items()}
            rows = (
                await session.execute(
                    text("SELECT etf_id, balance_paise FROM carry_buckets WHERE plan_id = :id"),
                    {"id": plan_id},
                )
            ).all()
        return {(ids[etf_id] if etf_id is not None else ""): balance for etf_id, balance in rows}

    async def save_carry(self, plan_id: int, buckets: dict[str, int]) -> None:
        async with self._sf() as session:
            ids = await self._ids(session)
            await session.execute(text("DELETE FROM carry_buckets WHERE plan_id = :id"), {"id": plan_id})
            now = datetime.now(UTC)
            for key, balance in buckets.items():
                await session.execute(
                    text(
                        """
                        INSERT INTO carry_buckets (plan_id, etf_id, balance_paise, updated_at)
                        VALUES (:plan_id, :etf_id, :balance, :updated_at)
                        """
                    ),
                    {
                        "plan_id": plan_id,
                        "etf_id": None if key == "" else ids[key],
                        "balance": balance,
                        "updated_at": now,
                    },
                )
            await session.commit()

    async def add_carry(self, plan_id: int, bucket: str, amount: int) -> None:
        current = await self.carry_of(plan_id)
        current[bucket] = current.get(bucket, 0) + amount
        await self.save_carry(plan_id, current)

    async def cash_for(self, plan_id: int) -> list[StoredCash]:
        async with self._sf() as session:
            rows = (
                await session.execute(
                    text(
                        """
                        SELECT c.id, c.plan_id, c.type, e.symbol, c.amount_paise, c.balance_after_paise,
                               c.decision_id, c.ref_id, c.ts
                        FROM cash_ledger c
                        LEFT JOIN etfs e ON e.id = c.etf_id
                        WHERE c.plan_id = :id
                        ORDER BY c.id
                        """
                    ),
                    {"id": plan_id},
                )
            ).all()
        return [_cash(row) for row in rows]

    async def cash_for_all(self) -> list[StoredCash]:
        async with self._sf() as session:
            rows = (
                await session.execute(
                    text(
                        """
                        SELECT c.id, c.plan_id, c.type, e.symbol, c.amount_paise, c.balance_after_paise,
                               c.decision_id, c.ref_id, c.ts
                        FROM cash_ledger c
                        LEFT JOIN etfs e ON e.id = c.etf_id
                        ORDER BY c.id
                        """
                    )
                )
            ).all()
        return [_cash(row) for row in rows]

    async def has_ref(self, ref: str) -> bool:
        async with self._sf() as session:
            found = (await session.execute(text("SELECT 1 FROM cash_ledger WHERE ref_id = :ref"), {"ref": ref})).first()
        return found is not None

    async def add_cash(self, row: StoredCash) -> StoredCash:
        if await self.has_ref(row.ref):
            return row
        async with self._sf() as session:
            ids = await self._ids(session)
            new_id = (
                await session.execute(
                    text(
                        """
                        INSERT INTO cash_ledger (
                            ts, plan_id, type, etf_id, amount_paise, balance_after_paise, decision_id, ref_id
                        ) VALUES (
                            :ts, :plan_id, :type, :etf_id, :amount, :balance, :decision_id, :ref
                        ) RETURNING id
                        """
                    ),
                    {
                        "ts": row.ts,
                        "plan_id": row.plan_id,
                        "type": row.type,
                        "etf_id": None if row.symbol is None else ids.get(row.symbol),
                        "amount": row.amount_paise,
                        "balance": row.balance_after_paise,
                        "decision_id": row.decision_id,
                        "ref": row.ref,
                    },
                )
            ).scalar_one()
            await session.commit()
        return StoredCash(
            new_id,
            row.plan_id,
            row.type,
            row.symbol,
            row.amount_paise,
            row.balance_after_paise,
            row.decision_id,
            row.ref,
            row.ts,
        )

    async def month_for(self, plan_id: int, month: str) -> MonthState | None:
        async with self._sf() as session:
            row = (
                await session.execute(
                    text(
                        """
                        SELECT plan_id, month, budget_paise, deployed_paise, trading_days
                        FROM month_states WHERE plan_id = :id AND month = :month
                        """
                    ),
                    {"id": plan_id, "month": month},
                )
            ).first()
        if row is None:
            return None
        return MonthState(*row)

    async def save_month(self, state: MonthState) -> None:
        async with self._sf() as session:
            await session.execute(
                text(
                    """
                    INSERT INTO month_states (plan_id, month, budget_paise, deployed_paise, trading_days)
                    VALUES (:plan_id, :month, :budget, :deployed, :days)
                    ON CONFLICT (plan_id, month) DO UPDATE SET
                        budget_paise = EXCLUDED.budget_paise,
                        deployed_paise = EXCLUDED.deployed_paise,
                        trading_days = EXCLUDED.trading_days
                    """
                ),
                {
                    "plan_id": state.plan_id,
                    "month": state.month,
                    "budget": state.budget_paise,
                    "deployed": state.deployed_paise,
                    "days": state.trading_days,
                },
            )
            await session.commit()

    async def decision_on(self, plan_id: int, trading_date: date) -> StoredDecision | None:
        async with self._sf() as session:
            row = (
                await session.execute(
                    text("SELECT id FROM daily_decisions WHERE plan_id = :id AND trading_date = :day"),
                    {"id": plan_id, "day": trading_date},
                )
            ).first()
            if row is None:
                return None
            return await self._decision(session, str(row[0]))

    async def decision_by_id(self, decision_id: str) -> StoredDecision | None:
        async with self._sf() as session:
            return await self._decision(session, decision_id)

    async def _decision(self, session, decision_id: str) -> StoredDecision | None:
        row = (
            (await session.execute(text("SELECT * FROM daily_decisions WHERE id = :id"), {"id": decision_id}))
            .mappings()
            .first()
        )
        if row is None:
            return None
        return StoredDecision(
            str(row["id"]),
            row["plan_id"],
            row["trading_date"],
            row["verdict"],
            _json(row["reasons"]),
            _json(row["inputs_snapshot"]),
            _json(row["per_etf"]),
            _json(row["carry_before"]),
            _json(row["carry_after"]),
            _json(row["model_votes"]),
            row["config_version"],
            row["evaluated_at"],
            row["replay_status"],
        )

    async def insert_decision(self, row: StoredDecision) -> StoredDecision:
        existing = await self.decision_on(row.plan_id, row.trading_date)
        if existing is not None:
            return existing
        async with self._sf() as session:
            await session.execute(
                text(
                    """
                    INSERT INTO daily_decisions (
                        id, plan_id, trading_date, verdict, reasons, inputs_snapshot, per_etf,
                        carry_before, carry_after, model_votes, config_version, evaluated_at, replay_status
                    ) VALUES (
                        :id, :plan_id, :trading_date, :verdict, CAST(:reasons AS jsonb), CAST(:snapshot AS jsonb),
                        CAST(:per_etf AS jsonb), CAST(:before AS jsonb), CAST(:after AS jsonb),
                        CAST(:votes AS jsonb), :config_version, :evaluated_at, :replay_status
                    )
                    """
                ),
                {
                    "id": row.id,
                    "plan_id": row.plan_id,
                    "trading_date": row.trading_date,
                    "verdict": row.verdict,
                    "reasons": json.dumps(row.reasons),
                    "snapshot": json.dumps(row.snapshot),
                    "per_etf": json.dumps(row.per_etf),
                    "before": json.dumps(row.carry_before),
                    "after": json.dumps(row.carry_after),
                    "votes": json.dumps(row.model_votes),
                    "config_version": row.config_version,
                    "evaluated_at": row.evaluated_at,
                    "replay_status": row.replay_status,
                },
            )
            await session.commit()
        return row

    async def list_decisions(self, plan_id: int | None = None) -> list[StoredDecision]:
        async with self._sf() as session:
            if plan_id is None:
                rows = (await session.execute(text("SELECT id FROM daily_decisions ORDER BY trading_date"))).all()
            else:
                rows = (
                    await session.execute(
                        text("SELECT id FROM daily_decisions WHERE plan_id = :id ORDER BY trading_date"),
                        {"id": plan_id},
                    )
                ).all()
            return [await self._decision(session, str(item[0])) for item in rows]

    async def search_decisions(self, needle: str, limit: int) -> list[StoredDecision]:
        pattern = "%" + needle.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"
        async with self._sf() as session:
            rows = (
                (
                    await session.execute(
                        text(
                            "SELECT id, plan_id, trading_date, verdict FROM daily_decisions "
                            "WHERE lower(CAST(id AS TEXT)) LIKE :pat ESCAPE '\\' "
                            "OR lower(CAST(verdict AS TEXT)) LIKE :pat ESCAPE '\\' "
                            "OR CAST(trading_date AS TEXT) LIKE :pat ESCAPE '\\' "
                            "ORDER BY trading_date DESC, id DESC LIMIT :limit"
                        ),
                        {"pat": pattern, "limit": limit},
                    )
                )
                .mappings()
                .all()
            )
        return [
            StoredDecision(
                id=str(row["id"]),
                plan_id=int(row["plan_id"]),
                trading_date=row["trading_date"],
                verdict=str(row["verdict"]),
                reasons=[],
                snapshot={},
                per_etf=[],
                carry_before={},
                carry_after={},
                model_votes=[],
                config_version=None,
                evaluated_at=datetime.now(UTC),
            )
            for row in rows
        ]

    async def set_replay(self, decision_id: str, status: str) -> None:
        async with self._sf() as session:
            await session.execute(
                text("UPDATE daily_decisions SET replay_status = :status WHERE id = :id"),
                {"id": decision_id, "status": status},
            )
            await session.commit()

    async def orders_for(self, decision_id: str) -> list[StoredOrder]:
        return [row for row in await self.list_orders() if row.decision_id == decision_id]

    async def list_orders(self) -> list[StoredOrder]:
        async with self._sf() as session:
            rows = (
                await session.execute(
                    text(
                        """
                        SELECT o.id, o.decision_id, d.plan_id, e.symbol, o.side, o.qty, o.limit_price_paise,
                               o.status, o.broker, o.client_order_id, o.attempt, o.reserved_from_carry_paise,
                               o.pull_paise, o.spend_paise, o.carry_bucket, o.product, o.order_type,
                               o.placed_at, o.closed_at
                        FROM orders o
                        JOIN daily_decisions d ON d.id = o.decision_id
                        JOIN etfs e ON e.id = o.etf_id
                        ORDER BY o.placed_at
                        """
                    )
                )
            ).all()
        return [_order(row) for row in rows]

    async def open_orders(self) -> list[StoredOrder]:
        return [row for row in await self.list_orders() if row.status in {"created", "placed", "partial"}]

    async def insert_order(self, row: StoredOrder) -> StoredOrder:
        async with self._sf() as session:
            ids = await self._ids(session)
            await session.execute(
                text(
                    """
                    INSERT INTO orders (
                        id, decision_id, etf_id, side, qty, order_type, limit_price_paise, product, status,
                        broker, client_order_id, attempt, reserved_from_carry_paise, pull_paise, spend_paise,
                        carry_bucket, raw_request, raw_response, placed_at, closed_at
                    ) VALUES (
                        :id, :decision_id, :etf_id, :side, :qty, :order_type, :limit_price, :product, :status,
                        :broker, :client_order_id, :attempt, :from_carry, :pull, :spend, :bucket,
                        '{}'::jsonb, '{}'::jsonb, :placed_at, :closed_at
                    )
                    """
                ),
                {
                    "id": row.id,
                    "decision_id": row.decision_id,
                    "etf_id": ids[row.symbol],
                    "side": row.side,
                    "qty": row.qty,
                    "order_type": row.order_type,
                    "limit_price": row.limit_price_paise,
                    "product": row.product,
                    "status": row.status,
                    "broker": row.broker,
                    "client_order_id": row.client_order_id,
                    "attempt": row.attempt,
                    "from_carry": row.from_carry_paise,
                    "pull": row.pull_paise,
                    "spend": row.spend_paise,
                    "bucket": row.carry_bucket,
                    "placed_at": row.placed_at,
                    "closed_at": row.closed_at,
                },
            )
            await session.commit()
        return row

    async def save_order(self, row: StoredOrder) -> None:
        async with self._sf() as session:
            await session.execute(
                text(
                    """
                    UPDATE orders SET status = :status, limit_price_paise = :limit_price, attempt = :attempt,
                        closed_at = :closed_at
                    WHERE id = :id
                    """
                ),
                {
                    "id": row.id,
                    "status": row.status,
                    "limit_price": row.limit_price_paise,
                    "attempt": row.attempt,
                    "closed_at": row.closed_at,
                },
            )
            await session.commit()

    async def fills_for(self, order_id: str) -> list[StoredFill]:
        return [row for row in await self.list_fills() if row.order_id == order_id]

    async def list_fills(self) -> list[StoredFill]:
        async with self._sf() as session:
            rows = (
                await session.execute(
                    text("SELECT id, order_id, qty, price_paise, ts, broker_trade_id FROM fills ORDER BY id")
                )
            ).all()
        return [StoredFill(row[0], str(row[1]), row[2], row[3], row[4], row[5]) for row in rows]

    async def insert_fill(self, row: StoredFill) -> StoredFill:
        async with self._sf() as session:
            new_id = (
                await session.execute(
                    text(
                        """
                        INSERT INTO fills (order_id, qty, price_paise, ts, broker_trade_id)
                        VALUES (:order_id, :qty, :price, :ts, :trade)
                        RETURNING id
                        """
                    ),
                    {
                        "order_id": row.order_id,
                        "qty": row.qty,
                        "price": row.price_paise,
                        "ts": row.ts,
                        "trade": row.broker_trade_id,
                    },
                )
            ).scalar_one()
            await session.commit()
        return StoredFill(new_id, row.order_id, row.qty, row.price_paise, row.ts, row.broker_trade_id)

    async def insert_charge(self, row: StoredCharge) -> None:
        async with self._sf() as session:
            schedule_id = (
                await session.execute(
                    text(
                        """
                        SELECT id FROM broker_cost_schedules WHERE broker = :broker
                        ORDER BY effective_from DESC LIMIT 1
                        """
                    ),
                    {"broker": row.schedule_name},
                )
            ).scalar()
            await session.execute(
                text(
                    """
                    INSERT INTO charges (
                        fill_id, brokerage_paise, stt_paise, stamp_paise, exchange_paise, sebi_paise,
                        gst_paise, dp_paise, total_paise, schedule_id
                    ) VALUES (
                        :fill_id, :brokerage, :stt, :stamp, :exchange, :sebi, :gst, :dp, :total, :schedule_id
                    )
                    ON CONFLICT (fill_id) DO NOTHING
                    """
                ),
                {
                    "fill_id": row.fill_id,
                    "brokerage": row.brokerage_paise,
                    "stt": row.stt_paise,
                    "stamp": row.stamp_paise,
                    "exchange": row.exchange_paise,
                    "sebi": row.sebi_paise,
                    "gst": row.gst_paise,
                    "dp": row.dp_paise,
                    "total": row.total_paise,
                    "schedule_id": schedule_id,
                },
            )
            await session.commit()

    async def list_charges(self) -> list[StoredCharge]:
        async with self._sf() as session:
            rows = (
                await session.execute(
                    text(
                        """
                        SELECT c.fill_id, c.brokerage_paise, c.stt_paise, c.stamp_paise, c.exchange_paise,
                               c.sebi_paise, c.gst_paise, c.dp_paise, c.total_paise, s.broker
                        FROM charges c
                        LEFT JOIN broker_cost_schedules s ON s.id = c.schedule_id
                        """
                    )
                )
            ).all()
        return [
            StoredCharge(row[0], row[1], row[2], row[3], row[4], row[5], row[6], row[7], row[8], row[9] or "")
            for row in rows
        ]

    async def list_lots(self) -> list[StoredLot]:
        async with self._sf() as session:
            rows = (
                await session.execute(
                    text(
                        """
                        SELECT l.id, e.symbol, l.fill_id, l.open_qty, l.remaining_qty,
                               l.cost_price_paise, l.acquired_date
                        FROM lots l JOIN etfs e ON e.id = l.etf_id ORDER BY l.id
                        """
                    )
                )
            ).all()
        return [StoredLot(row[0], row[1], row[2], row[3], row[4], row[5], row[6]) for row in rows]

    async def insert_lot(self, row: StoredLot) -> StoredLot:
        async with self._sf() as session:
            ids = await self._ids(session)
            new_id = (
                await session.execute(
                    text(
                        """
                        INSERT INTO lots (etf_id, fill_id, open_qty, remaining_qty, cost_price_paise, acquired_date)
                        VALUES (:etf_id, :fill_id, :open_qty, :remaining, :cost, :acquired)
                        RETURNING id
                        """
                    ),
                    {
                        "etf_id": ids[row.symbol],
                        "fill_id": row.fill_id,
                        "open_qty": row.open_qty,
                        "remaining": row.remaining_qty,
                        "cost": row.cost_price_paise,
                        "acquired": row.acquired,
                    },
                )
            ).scalar_one()
            await session.commit()
        return StoredLot(
            new_id, row.symbol, row.fill_id, row.open_qty, row.remaining_qty, row.cost_price_paise, row.acquired
        )


def _cash(row) -> StoredCash:
    decision_id = None if row[6] is None else str(row[6])
    return StoredCash(row[0], row[1], row[2], row[3], row[4], row[5], decision_id, row[7], row[8])


def _order(row) -> StoredOrder:
    return StoredOrder(
        str(row[0]),
        str(row[1]),
        row[2],
        row[3],
        row[4],
        row[5],
        row[6],
        row[7],
        row[8],
        row[9],
        row[10],
        row[11],
        row[12],
        row[13],
        row[14],
        row[15],
        row[16],
        row[17],
        row[18],
    )
