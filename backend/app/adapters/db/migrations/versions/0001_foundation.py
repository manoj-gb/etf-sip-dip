"""Foundation tables.

Revision ID: 0001_foundation
Revises:
Create Date: 2026-11-10
"""

from alembic import op

revision = "0001_foundation"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        """
        CREATE TYPE job_status AS ENUM ('started', 'succeeded', 'failed', 'skipped');
        CREATE TYPE calendar_source AS ENUM ('nse', 'override');
        CREATE TYPE provider_kind AS ENUM ('broker', 'data');
        CREATE TYPE breaker_state AS ENUM ('closed', 'open', 'half_open');

        CREATE TABLE config_versions (
            id bigserial PRIMARY KEY,
            created_at timestamptz NOT NULL,
            actor text NOT NULL,
            snapshot jsonb NOT NULL,
            diff jsonb NOT NULL,
            reason text NULL,
            rolled_back_from bigint NULL REFERENCES config_versions(id)
        );

        CREATE TABLE audit_events (
            id bigserial PRIMARY KEY,
            ts timestamptz NOT NULL,
            actor text NOT NULL,
            event_type text NOT NULL,
            entity_type text NOT NULL,
            entity_id text NOT NULL,
            correlation_id uuid NOT NULL,
            config_version bigint NULL REFERENCES config_versions(id),
            payload jsonb NOT NULL
        );
        CREATE INDEX ix_audit_events_event_type ON audit_events (event_type);
        CREATE INDEX ix_audit_events_correlation_id ON audit_events (correlation_id);
        CREATE INDEX ix_audit_events_ts ON audit_events (ts);

        CREATE FUNCTION audit_events_immutable() RETURNS trigger
        LANGUAGE plpgsql AS $$
        BEGIN
            RAISE EXCEPTION 'audit_events is append-only';
        END;
        $$;

        CREATE TRIGGER audit_events_no_modify
            BEFORE UPDATE OR DELETE ON audit_events
            FOR EACH ROW EXECUTE FUNCTION audit_events_immutable();

        CREATE TABLE job_runs (
            id bigserial PRIMARY KEY,
            job_name text NOT NULL,
            trading_date date NOT NULL,
            slot text NOT NULL DEFAULT '',
            status job_status NOT NULL,
            started_at timestamptz NOT NULL,
            finished_at timestamptz NULL,
            config_version bigint NULL REFERENCES config_versions(id),
            detail jsonb NOT NULL DEFAULT '{}'::jsonb,
            CONSTRAINT uq_job_run UNIQUE (job_name, trading_date, slot)
        );

        CREATE TABLE trading_calendar (
            date date PRIMARY KEY,
            is_trading_day boolean NOT NULL,
            session_open time NULL,
            session_close time NULL,
            note text NULL,
            source calendar_source NOT NULL
        );

        CREATE TABLE provider_status (
            provider text PRIMARY KEY,
            kind provider_kind NOT NULL,
            last_ok timestamptz NULL,
            last_error text NULL,
            consecutive_failures integer NOT NULL DEFAULT 0,
            breaker_state breaker_state NOT NULL DEFAULT 'closed',
            opened_at timestamptz NULL,
            next_probe_at timestamptz NULL,
            last_latency_ms integer NULL
        );

        CREATE TABLE login_attempts (
            id bigserial PRIMARY KEY,
            ts timestamptz NOT NULL,
            ip text NOT NULL,
            success boolean NOT NULL,
            locked_until timestamptz NULL
        );

        CREATE TABLE broker_cost_schedules (
            id bigserial PRIMARY KEY,
            broker text NOT NULL,
            effective_from date NOT NULL,
            brokerage_delivery_pct numeric NOT NULL,
            brokerage_delivery_flat_paise integer NOT NULL,
            brokerage_min_paise integer NOT NULL,
            stt_buy_pct numeric NOT NULL,
            stt_sell_pct numeric NOT NULL,
            stamp_buy_pct numeric NOT NULL,
            exchange_pct numeric NOT NULL,
            sebi_per_crore_paise integer NOT NULL,
            gst_pct numeric NOT NULL,
            dp_charge_sell_paise integer NOT NULL,
            pledge_fee_paise integer NOT NULL,
            notes text NULL
        );

        INSERT INTO broker_cost_schedules (
            broker, effective_from, brokerage_delivery_pct, brokerage_delivery_flat_paise,
            brokerage_min_paise, stt_buy_pct, stt_sell_pct, stamp_buy_pct, exchange_pct,
            sebi_per_crore_paise, gst_pct, dp_charge_sell_paise, pledge_fee_paise, notes
        ) VALUES (
            'dhan', DATE '2026-01-01', 0, 0, 0,
            0.001, 0.001, 0.00015, 0.00003,
            1000, 0.18, 1475, 1500,
            'Delivery ETF schedule from docs/architecture/cost-comparison.md'
        );

        CREATE TABLE encrypted_secrets (
            name text PRIMARY KEY,
            ciphertext bytea NOT NULL,
            updated_at timestamptz NOT NULL,
            expires_at timestamptz NULL
        );
        """
    )


def downgrade() -> None:
    op.execute(
        """
        DROP TABLE IF EXISTS encrypted_secrets;
        DROP TABLE IF EXISTS broker_cost_schedules;
        DROP TABLE IF EXISTS login_attempts;
        DROP TABLE IF EXISTS provider_status;
        DROP TABLE IF EXISTS trading_calendar;
        DROP TABLE IF EXISTS job_runs;
        DROP TABLE IF EXISTS audit_events;
        DROP FUNCTION IF EXISTS audit_events_immutable();
        DROP TABLE IF EXISTS config_versions;
        DROP TYPE IF EXISTS breaker_state;
        DROP TYPE IF EXISTS provider_kind;
        DROP TYPE IF EXISTS calendar_source;
        DROP TYPE IF EXISTS job_status;
        """
    )
