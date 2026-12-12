"""Backtest runs, sweeps and projections in schema backtest. See ADR-007.

Revision ID: 0006_backtest
Revises: 0005_ml_lab
Create Date: 2026-12-12

Money inside jsonb is integer paise. Result rows are insert-only at the application layer.
"""

from alembic import op

revision = "0006_backtest"
down_revision = "0005_ml_lab"
branch_labels = None
depends_on = None

SEARCH_PATH = "app, etf, sip, ml, backtest, public"
PREVIOUS_SEARCH_PATH = "app, etf, sip, ml, public"


def _set_search_path(path: str) -> None:
    op.execute(
        "DO $$ BEGIN EXECUTE format('ALTER DATABASE %I SET search_path = " + path + "', current_database()); END $$"
    )


def upgrade() -> None:
    op.execute("CREATE SCHEMA IF NOT EXISTS backtest")
    op.execute(
        """
        CREATE TABLE backtest.backtest_runs (
            id bigserial PRIMARY KEY,
            created_at timestamptz NOT NULL,
            name text NOT NULL,
            status text NOT NULL CHECK (status IN ('queued', 'running', 'done', 'failed')),
            config_snapshot jsonb NOT NULL,
            data_window jsonb NOT NULL,
            progress numeric NOT NULL,
            error text NULL
        );

        CREATE TABLE backtest.backtest_results (
            run_id bigint NOT NULL REFERENCES backtest.backtest_runs(id),
            strategy text NOT NULL CHECK (
                strategy IN (
                    'dip_sip', 'daily_sip', 'fixed_day_sip', 'lump_sum', 'equal_weight_hold', 'ml_gated'
                )
            ),
            metrics jsonb NOT NULL,
            equity_curve jsonb NOT NULL,
            cashflows jsonb NOT NULL,
            per_etf jsonb NOT NULL,
            PRIMARY KEY (run_id, strategy)
        );

        CREATE TABLE backtest.backtest_trades (
            id bigserial PRIMARY KEY,
            run_id bigint NOT NULL REFERENCES backtest.backtest_runs(id),
            strategy text NOT NULL,
            trading_date date NOT NULL,
            symbol text NOT NULL,
            qty integer NOT NULL,
            price_paise bigint NOT NULL,
            amount_paise bigint NOT NULL,
            charges_paise bigint NOT NULL,
            reason text NOT NULL
        );

        CREATE TABLE backtest.sweeps (
            id bigserial PRIMARY KEY,
            base_run_config jsonb NOT NULL,
            grid jsonb NOT NULL,
            split jsonb NOT NULL,
            status text NOT NULL CHECK (status IN ('queued', 'running', 'done', 'failed')),
            created_at timestamptz NOT NULL
        );

        CREATE TABLE backtest.sweep_cells (
            id bigserial PRIMARY KEY,
            sweep_id bigint NOT NULL REFERENCES backtest.sweeps(id),
            params jsonb NOT NULL,
            status text NOT NULL CHECK (status IN ('queued', 'running', 'done', 'failed')),
            error text NULL,
            in_sample jsonb NOT NULL,
            out_of_sample jsonb NOT NULL,
            rank_in_sample integer NULL,
            degradation numeric NULL
        );

        CREATE TABLE backtest.attribution_results (
            run_id bigint NOT NULL REFERENCES backtest.backtest_runs(id),
            step text NOT NULL CHECK (
                step IN ('reference', 'low_cost_etf', 'smallmid_tilt', 'dip_timing', 'leverage_future')
            ),
            xirr numeric NULL,
            increment numeric NULL,
            ci_low numeric NULL,
            ci_high numeric NULL,
            PRIMARY KEY (run_id, step)
        );

        CREATE TABLE backtest.projections (
            id bigserial PRIMARY KEY,
            created_at timestamptz NOT NULL,
            plan_id bigint NULL REFERENCES sip.sip_plans(id) ON DELETE SET NULL,
            inputs jsonb NOT NULL,
            outputs jsonb NOT NULL
        );

        CREATE INDEX ix_backtest_runs_created ON backtest.backtest_runs (created_at);
        CREATE INDEX ix_backtest_trades_run ON backtest.backtest_trades (run_id);
        CREATE INDEX ix_sweep_cells_sweep ON backtest.sweep_cells (sweep_id);
        """
    )
    _set_search_path(SEARCH_PATH)


def downgrade() -> None:
    op.execute(
        """
        DROP TABLE IF EXISTS backtest.projections;
        DROP TABLE IF EXISTS backtest.attribution_results;
        DROP TABLE IF EXISTS backtest.sweep_cells;
        DROP TABLE IF EXISTS backtest.sweeps;
        DROP TABLE IF EXISTS backtest.backtest_trades;
        DROP TABLE IF EXISTS backtest.backtest_results;
        DROP TABLE IF EXISTS backtest.backtest_runs;
        """
    )
    _set_search_path(PREVIOUS_SEARCH_PATH)
    op.execute("DROP SCHEMA IF EXISTS backtest")
