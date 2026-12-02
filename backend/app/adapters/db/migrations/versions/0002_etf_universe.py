"""ETF universe tables.

Revision ID: 0002_etf_universe
Revises: 0001_foundation
Create Date: 2026-11-11
"""

from alembic import op

revision = "0002_etf_universe"
down_revision = "0001_foundation"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        """
        CREATE TABLE indices (
            id bigserial PRIMARY KEY,
            name text NOT NULL UNIQUE,
            provider text NOT NULL,
            has_tri boolean NOT NULL DEFAULT false
        );

        CREATE TABLE etfs (
            id bigserial PRIMARY KEY,
            symbol text NOT NULL UNIQUE,
            isin text NOT NULL,
            name text NOT NULL,
            amc text NOT NULL DEFAULT '',
            category text NOT NULL,
            underlying_index_id bigint NULL REFERENCES indices(id),
            listing_date date NULL,
            status text NOT NULL CHECK (status IN ('active', 'suspended', 'delisted')),
            category_override boolean NOT NULL DEFAULT false,
            created_at timestamptz NOT NULL
        );

        CREATE TABLE etf_daily_bars (
            etf_id bigint NOT NULL REFERENCES etfs(id),
            trading_date date NOT NULL,
            open numeric NOT NULL,
            high numeric NOT NULL,
            low numeric NOT NULL,
            close numeric NOT NULL,
            adj_close numeric NOT NULL,
            volume bigint NOT NULL,
            traded_value numeric NOT NULL,
            source text NOT NULL,
            PRIMARY KEY (etf_id, trading_date)
        );

        CREATE TABLE etf_inav (
            etf_id bigint NOT NULL REFERENCES etfs(id),
            trading_date date NOT NULL,
            ts time NOT NULL DEFAULT '00:00:00',
            inav numeric NULL,
            nav_eod numeric NULL,
            source text NOT NULL,
            PRIMARY KEY (etf_id, trading_date, ts)
        );

        CREATE TABLE etf_fundamentals (
            etf_id bigint NOT NULL REFERENCES etfs(id),
            as_of date NOT NULL,
            aum_inr numeric NULL,
            expense_ratio_pct numeric NULL,
            source text NOT NULL,
            PRIMARY KEY (etf_id, as_of)
        );

        CREATE TABLE index_daily (
            index_id bigint NOT NULL REFERENCES indices(id),
            trading_date date NOT NULL,
            close numeric NULL,
            tri_close numeric NULL,
            source text NOT NULL,
            PRIMARY KEY (index_id, trading_date)
        );

        CREATE TABLE etf_metric_snapshots (
            etf_id bigint NOT NULL REFERENCES etfs(id),
            as_of date NOT NULL,
            metrics jsonb NOT NULL,
            PRIMARY KEY (etf_id, as_of)
        );

        CREATE TABLE saved_screens (
            id bigserial PRIMARY KEY,
            name text NOT NULL,
            filters jsonb NOT NULL,
            sort jsonb NULL,
            is_preset boolean NOT NULL DEFAULT false,
            created_at timestamptz NOT NULL
        );

        CREATE TABLE ingest_runs (
            id bigserial PRIMARY KEY,
            source text NOT NULL,
            trading_date date NOT NULL,
            status text NOT NULL,
            rows integer NOT NULL,
            error text NULL,
            started_at timestamptz NOT NULL,
            finished_at timestamptz NULL
        );

        CREATE TABLE basket_draft (
            symbol text PRIMARY KEY REFERENCES etfs(symbol),
            target_weight numeric NOT NULL DEFAULT 0,
            added_at timestamptz NOT NULL
        );

        CREATE MATERIALIZED VIEW etf_metrics_latest AS
        SELECT
            e.symbol,
            e.name,
            e.category,
            e.status,
            s.as_of,
            (s.metrics->'return_1m'->>'value')::numeric AS return_1m,
            (s.metrics->'return_1y'->>'value')::numeric AS return_1y,
            (s.metrics->'cagr_5y'->>'value')::numeric AS cagr_5y,
            (s.metrics->'vol'->>'value')::numeric AS vol,
            (s.metrics->'beta'->>'value')::numeric AS beta,
            (s.metrics->'alpha'->>'value')::numeric AS alpha,
            (s.metrics->'sharpe'->>'value')::numeric AS sharpe,
            (s.metrics->'sortino'->>'value')::numeric AS sortino,
            (s.metrics->'max_dd'->>'value')::numeric AS max_dd,
            (s.metrics->'tracking_error'->>'value')::numeric AS tracking_error,
            (s.metrics->'tracking_diff_1y'->>'value')::numeric AS tracking_diff_1y,
            (s.metrics->'premium_pct'->>'value')::numeric AS premium_pct,
            (s.metrics->'avg_traded_value_3m'->>'value')::numeric AS avg_traded_value_3m,
            (s.metrics->'aum_inr'->>'value')::numeric AS aum_inr,
            (s.metrics->'expense_ratio_pct'->>'value')::numeric AS expense_ratio_pct,
            (s.metrics->'dist_sma_10'->>'value')::numeric AS dist_sma_10,
            (s.metrics->'dist_sma_50'->>'value')::numeric AS dist_sma_50,
            (s.metrics->'dist_sma_100'->>'value')::numeric AS dist_sma_100,
            (s.metrics->'dist_sma_200'->>'value')::numeric AS dist_sma_200,
            (s.metrics->'week52_pos'->>'value')::numeric AS week52_pos,
            (s.metrics->'dip_freq_60d'->>'value')::numeric AS dip_freq_60d
        FROM etfs e
        JOIN etf_metric_snapshots s ON s.etf_id = e.id
        WHERE s.as_of = (
            SELECT max(s2.as_of) FROM etf_metric_snapshots s2 WHERE s2.etf_id = e.id
        );
        CREATE UNIQUE INDEX uq_etf_metrics_latest_symbol ON etf_metrics_latest (symbol);
        """
    )


def downgrade() -> None:
    op.execute(
        """
        DROP MATERIALIZED VIEW IF EXISTS etf_metrics_latest;
        DROP TABLE IF EXISTS basket_draft;
        DROP TABLE IF EXISTS ingest_runs;
        DROP TABLE IF EXISTS saved_screens;
        DROP TABLE IF EXISTS etf_metric_snapshots;
        DROP TABLE IF EXISTS index_daily;
        DROP TABLE IF EXISTS etf_fundamentals;
        DROP TABLE IF EXISTS etf_inav;
        DROP TABLE IF EXISTS etf_daily_bars;
        DROP TABLE IF EXISTS etfs;
        DROP TABLE IF EXISTS indices;
        """
    )
