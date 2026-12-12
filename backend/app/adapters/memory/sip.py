"""In-memory SIP ledger. Unit tests and STORAGE=memory use this."""

from __future__ import annotations

from app.domain.sip.stored import (
    MonthState,
    Plan,
    StoredCash,
    StoredCharge,
    StoredDecision,
    StoredFill,
    StoredLot,
    StoredOrder,
)


class MemorySipRepo:
    def __init__(self) -> None:
        self.plans: list[Plan] = []
        self.carry: dict[int, dict[str, int]] = {}
        self.cash: list[StoredCash] = []
        self.decisions: list[StoredDecision] = []
        self.orders: list[StoredOrder] = []
        self.fills: list[StoredFill] = []
        self.charges: list[StoredCharge] = []
        self.lots: list[StoredLot] = []
        self.months: dict[tuple[int, str], MonthState] = {}
        self._ids = {"plan": 1, "cash": 1, "fill": 1, "lot": 1}

    def _next(self, name: str) -> int:
        value = self._ids[name]
        self._ids[name] += 1
        return value

    async def list_plans(self) -> list[Plan]:
        return list(self.plans)

    async def get_plan(self, plan_id: int) -> Plan | None:
        for plan in self.plans:
            if plan.id == plan_id:
                return plan
        return None

    async def insert_plan(self, plan: Plan) -> Plan:
        plan.id = self._next("plan")
        self.plans.append(plan)
        self.carry[plan.id] = {}
        return plan

    async def save_plan(self, plan: Plan) -> None:
        for index, current in enumerate(self.plans):
            if current.id == plan.id:
                self.plans[index] = plan
                return

    async def carry_of(self, plan_id: int) -> dict[str, int]:
        return dict(self.carry.get(plan_id, {}))

    async def save_carry(self, plan_id: int, buckets: dict[str, int]) -> None:
        self.carry[plan_id] = {key: value for key, value in buckets.items()}

    async def add_carry(self, plan_id: int, bucket: str, amount: int) -> None:
        current = self.carry.setdefault(plan_id, {})
        current[bucket] = current.get(bucket, 0) + amount

    async def cash_for(self, plan_id: int) -> list[StoredCash]:
        return [row for row in self.cash if row.plan_id == plan_id]

    async def cash_for_all(self) -> list[StoredCash]:
        return list(self.cash)

    async def has_ref(self, ref: str) -> bool:
        return any(row.ref == ref for row in self.cash)

    async def add_cash(self, row: StoredCash) -> StoredCash:
        if await self.has_ref(row.ref):
            return next(item for item in self.cash if item.ref == row.ref)
        stored = StoredCash(
            self._next("cash"),
            row.plan_id,
            row.type,
            row.symbol,
            row.amount_paise,
            row.balance_after_paise,
            row.decision_id,
            row.ref,
            row.ts,
        )
        self.cash.append(stored)
        return stored

    async def month_for(self, plan_id: int, month: str) -> MonthState | None:
        return self.months.get((plan_id, month))

    async def save_month(self, state: MonthState) -> None:
        self.months[(state.plan_id, state.month)] = state

    async def decision_on(self, plan_id: int, trading_date) -> StoredDecision | None:
        for row in self.decisions:
            if row.plan_id == plan_id and row.trading_date == trading_date:
                return row
        return None

    async def decision_by_id(self, decision_id: str) -> StoredDecision | None:
        for row in self.decisions:
            if row.id == decision_id:
                return row
        return None

    async def insert_decision(self, row: StoredDecision) -> StoredDecision:
        existing = await self.decision_on(row.plan_id, row.trading_date)
        if existing is not None:
            return existing
        self.decisions.append(row)
        return row

    async def list_decisions(self, plan_id: int | None = None) -> list[StoredDecision]:
        rows = self.decisions if plan_id is None else [row for row in self.decisions if row.plan_id == plan_id]
        return list(rows)

    async def search_decisions(self, needle: str, limit: int) -> list[StoredDecision]:
        hits = [
            row for row in self.decisions if needle in f"{row.id} {row.verdict} {row.trading_date.isoformat()}".lower()
        ]
        hits.sort(key=lambda row: (row.trading_date, row.id), reverse=True)
        return hits[:limit]

    async def set_replay(self, decision_id: str, status: str) -> None:
        for row in self.decisions:
            if row.id == decision_id:
                row.replay_status = status

    async def orders_for(self, decision_id: str) -> list[StoredOrder]:
        return [row for row in self.orders if row.decision_id == decision_id]

    async def list_orders(self) -> list[StoredOrder]:
        return list(self.orders)

    async def open_orders(self) -> list[StoredOrder]:
        return [row for row in self.orders if row.status in {"created", "placed", "partial"}]

    async def insert_order(self, row: StoredOrder) -> StoredOrder:
        self.orders.append(row)
        return row

    async def save_order(self, row: StoredOrder) -> None:
        for index, current in enumerate(self.orders):
            if current.id == row.id:
                self.orders[index] = row
                return

    async def fills_for(self, order_id: str) -> list[StoredFill]:
        return [row for row in self.fills if row.order_id == order_id]

    async def list_fills(self) -> list[StoredFill]:
        return list(self.fills)

    async def insert_fill(self, row: StoredFill) -> StoredFill:
        stored = StoredFill(self._next("fill"), row.order_id, row.qty, row.price_paise, row.ts, row.broker_trade_id)
        self.fills.append(stored)
        return stored

    async def insert_charge(self, row: StoredCharge) -> None:
        if any(item.fill_id == row.fill_id for item in self.charges):
            return
        self.charges.append(row)

    async def list_charges(self) -> list[StoredCharge]:
        return list(self.charges)

    async def list_lots(self) -> list[StoredLot]:
        return list(self.lots)

    async def insert_lot(self, row: StoredLot) -> StoredLot:
        stored = StoredLot(
            self._next("lot"),
            row.symbol,
            row.fill_id,
            row.open_qty,
            row.remaining_qty,
            row.cost_price_paise,
            row.acquired,
        )
        self.lots.append(stored)
        return stored
