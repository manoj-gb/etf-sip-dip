"""SIP plans, decisions, orders, and the paper ledger.

Revision ID: 0003_sip_engine
Revises: 0002_etf_universe
Create Date: 2026-12-02
"""

from alembic import op

revision = "0003_sip_engine"
down_revision = "0002_etf_universe"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        """
        CREATE TYPE sip_plan_status AS ENUM ('draft', 'active', 'paused', 'ended');
        CREATE TYPE decision_verdict AS ENUM ('BUY', 'SKIP', 'FORCED_BUY', 'BLOCKED', 'SKIP_DATA', 'ERROR');
        CREATE TYPE replay_status AS ENUM ('unreplayed', 'match', 'mismatch');
        CREATE TYPE order_status AS ENUM ('created', 'placed', 'partial', 'filled', 'cancelled', 'rejected');
        CREATE TYPE cash_entry_type AS ENUM (
            'QUOTA_ACCRUAL', 'DEPLOYMENT', 'CHARGE', 'REFUND_UNFILLED', 'ADJUSTMENT', 'MONTH_ROLLOVER'
        );

        CREATE TABLE sip_plans (
            id bigserial PRIMARY KEY,
            name text NOT NULL,
            status sip_plan_status NOT NULL,
            monthly_budget_paise bigint NOT NULL,
            start_date date NULL,
            end_date date NULL,
            config_version bigint NULL REFERENCES config_versions(id),
            created_at timestamptz NOT NULL,
            pending_budget_paise bigint NULL,
            pending_allocations jsonb NULL,
            pending_effective date NULL
        );

        CREATE TABLE plan_allocations (
            plan_id bigint NOT NULL REFERENCES sip_plans(id),
            etf_id bigint NOT NULL REFERENCES etfs(id),
            target_weight numeric NOT NULL,
            min_weight numeric NOT NULL,
            max_weight numeric NOT NULL,
            PRIMARY KEY (plan_id, etf_id)
        );

        CREATE TABLE month_states (
            plan_id bigint NOT NULL REFERENCES sip_plans(id),
            month text NOT NULL,
            budget_paise bigint NOT NULL,
            deployed_paise bigint NOT NULL,
            trading_days integer NOT NULL,
            PRIMARY KEY (plan_id, month)
        );

        CREATE TABLE carry_buckets (
            id bigserial PRIMARY KEY,
            plan_id bigint NOT NULL REFERENCES sip_plans(id),
            etf_id bigint NULL REFERENCES etfs(id),
            balance_paise bigint NOT NULL,
            updated_at timestamptz NOT NULL
        );
        CREATE UNIQUE INDEX uq_carry_pool ON carry_buckets (plan_id) WHERE etf_id IS NULL;
        CREATE UNIQUE INDEX uq_carry_etf ON carry_buckets (plan_id, etf_id) WHERE etf_id IS NOT NULL;

        CREATE TABLE daily_decisions (
            id uuid PRIMARY KEY,
            plan_id bigint NOT NULL REFERENCES sip_plans(id),
            trading_date date NOT NULL,
            verdict decision_verdict NOT NULL,
            reasons jsonb NOT NULL,
            inputs_snapshot jsonb NOT NULL,
            per_etf jsonb NOT NULL,
            carry_before jsonb NOT NULL,
            carry_after jsonb NOT NULL,
            model_votes jsonb NOT NULL,
            config_version bigint NULL REFERENCES config_versions(id),
            evaluated_at timestamptz NOT NULL,
            replay_status replay_status NOT NULL DEFAULT 'unreplayed',
            UNIQUE (plan_id, trading_date)
        );

        CREATE TABLE orders (
            id uuid PRIMARY KEY,
            decision_id uuid NOT NULL REFERENCES daily_decisions(id),
            etf_id bigint NOT NULL REFERENCES etfs(id),
            side text NOT NULL,
            qty integer NOT NULL,
            order_type text NOT NULL,
            limit_price_paise bigint NOT NULL,
            product text NOT NULL,
            status order_status NOT NULL,
            broker text NOT NULL,
            broker_order_id text NULL,
            client_order_id text NOT NULL UNIQUE,
            attempt integer NOT NULL,
            reserved_from_carry_paise bigint NOT NULL DEFAULT 0,
            pull_paise bigint NOT NULL DEFAULT 0,
            spend_paise bigint NOT NULL DEFAULT 0,
            carry_bucket text NOT NULL DEFAULT '',
            raw_request jsonb NOT NULL,
            raw_response jsonb NOT NULL,
            placed_at timestamptz NULL,
            closed_at timestamptz NULL
        );

        CREATE TABLE fills (
            id bigserial PRIMARY KEY,
            order_id uuid NOT NULL REFERENCES orders(id),
            qty integer NOT NULL,
            price_paise bigint NOT NULL,
            ts timestamptz NOT NULL,
            broker_trade_id text NOT NULL UNIQUE
        );

        CREATE TABLE charges (
            id bigserial PRIMARY KEY,
            fill_id bigint NOT NULL UNIQUE REFERENCES fills(id),
            brokerage_paise bigint NOT NULL,
            stt_paise bigint NOT NULL,
            stamp_paise bigint NOT NULL,
            exchange_paise bigint NOT NULL,
            sebi_paise bigint NOT NULL,
            gst_paise bigint NOT NULL,
            dp_paise bigint NOT NULL,
            total_paise bigint NOT NULL,
            schedule_id bigint NULL REFERENCES broker_cost_schedules(id)
        );

        CREATE TABLE lots (
            id bigserial PRIMARY KEY,
            etf_id bigint NOT NULL REFERENCES etfs(id),
            fill_id bigint NOT NULL REFERENCES fills(id),
            open_qty integer NOT NULL,
            remaining_qty integer NOT NULL,
            cost_price_paise bigint NOT NULL,
            acquired_date date NOT NULL
        );

        CREATE TABLE cash_ledger (
            id bigserial PRIMARY KEY,
            ts timestamptz NOT NULL,
            plan_id bigint NOT NULL REFERENCES sip_plans(id),
            type cash_entry_type NOT NULL,
            etf_id bigint NULL REFERENCES etfs(id),
            amount_paise bigint NOT NULL,
            balance_after_paise bigint NOT NULL,
            decision_id uuid NULL REFERENCES daily_decisions(id),
            ref_id text NOT NULL UNIQUE
        );

        CREATE TABLE paper_state (
            id integer PRIMARY KEY DEFAULT 1 CHECK (id = 1),
            seed integer NOT NULL,
            slippage_bps integer NOT NULL
        );
        INSERT INTO paper_state (seed, slippage_bps) VALUES (1, 5);

        CREATE VIEW holdings AS
        SELECT
            l.etf_id,
            e.symbol,
            SUM(l.remaining_qty)::bigint AS qty,
            CASE
                WHEN SUM(l.remaining_qty) = 0 THEN 0
                ELSE (SUM(l.remaining_qty * l.cost_price_paise) / SUM(l.remaining_qty))::bigint
            END AS avg_cost_paise,
            SUM(l.remaining_qty * l.cost_price_paise)::bigint AS invested_paise
        FROM lots l
        JOIN etfs e ON e.id = l.etf_id
        GROUP BY l.etf_id, e.symbol;

        INSERT INTO broker_cost_schedules (
            broker, effective_from, brokerage_delivery_pct, brokerage_delivery_flat_paise,
            brokerage_min_paise, stt_buy_pct, stt_sell_pct, stamp_buy_pct, exchange_pct,
            sebi_per_crore_paise, gst_pct, dp_charge_sell_paise, pledge_fee_paise, notes
        ) VALUES
        (
            'zerodha', DATE '2026-01-01', 0, 0, 0,
            0.001, 0.001, 0.00015, 0.00003,
            1000, 0.18, 1534, 3000,
            'Delivery ETF schedule from docs/architecture/cost-comparison.md'
        ),
        (
            'groww', DATE '2026-01-01', 0.001, 2000, 500,
            0.001, 0.001, 0.00015, 0.00003,
            1000, 0.18, 2360, 2000,
            '0.1 percent or Rs 20, minimum Rs 5'
        ),
        (
            'angel', DATE '2026-01-01', 0.001, 2000, 500,
            0.001, 0.001, 0.00015, 0.00003,
            1000, 0.18, 2360, 2000,
            '0.1 percent or Rs 20, minimum Rs 5'
        );
        """
    )


def downgrade() -> None:
    op.execute(
        """
        DELETE FROM broker_cost_schedules WHERE broker IN ('zerodha', 'groww', 'angel');
        DROP VIEW IF EXISTS holdings;
        DROP TABLE IF EXISTS paper_state;
        DROP TABLE IF EXISTS cash_ledger;
        DROP TABLE IF EXISTS lots;
        DROP TABLE IF EXISTS charges;
        DROP TABLE IF EXISTS fills;
        DROP TABLE IF EXISTS orders;
        DROP TABLE IF EXISTS daily_decisions;
        DROP TABLE IF EXISTS carry_buckets;
        DROP TABLE IF EXISTS month_states;
        DROP TABLE IF EXISTS plan_allocations;
        DROP TABLE IF EXISTS sip_plans;
        DROP TYPE IF EXISTS cash_entry_type;
        DROP TYPE IF EXISTS order_status;
        DROP TYPE IF EXISTS replay_status;
        DROP TYPE IF EXISTS decision_verdict;
        DROP TYPE IF EXISTS sip_plan_status;
        """
    )
