"""Model lab tables in schema ml. See ADR-007.

Revision ID: 0005_ml_lab
Revises: 0004_schemas
Create Date: 2026-12-12

Prices on outcomes are integer paise. Probabilities and returns are numeric.
"""

from alembic import op

revision = "0005_ml_lab"
down_revision = "0004_schemas"
branch_labels = None
depends_on = None

SEARCH_PATH = "app, etf, sip, ml, public"
PREVIOUS_SEARCH_PATH = "app, etf, sip, public"


def _set_search_path(path: str) -> None:
    op.execute(
        "DO $$ BEGIN EXECUTE format('ALTER DATABASE %I SET search_path = " + path + "', current_database()); END $$"
    )


def upgrade() -> None:
    op.execute("CREATE SCHEMA IF NOT EXISTS ml")
    op.execute(
        """
        CREATE TYPE ml.model_kind AS ENUM (
            'baseline', 'sklearn', 'boosting', 'ensemble', 'external'
        );
        CREATE TYPE ml.model_mode AS ENUM ('off', 'shadow', 'gating');
        CREATE TYPE ml.run_kind AS ENUM ('train', 'walk_forward');
        CREATE TYPE ml.prediction_label AS ENUM ('up', 'flat', 'down', 'abstain');
        CREATE TYPE ml.metric_scope AS ENUM (
            'walk_forward', 'live_30d', 'live_90d', 'live_all'
        );
        CREATE TYPE ml.promotion_actor AS ENUM ('user', 'auto');

        CREATE TABLE ml.model_registry (
            id bigserial PRIMARY KEY,
            key text NOT NULL UNIQUE,
            kind ml.model_kind NOT NULL,
            mode ml.model_mode NOT NULL,
            params jsonb NOT NULL,
            pinned_version text NULL,
            created_at timestamptz NOT NULL,
            mode_changed_at timestamptz NOT NULL
        );

        CREATE TABLE ml.dataset_versions (
            id bigserial PRIMARY KEY,
            feature_set_version text NOT NULL,
            label_spec jsonb NOT NULL,
            date_from date NOT NULL,
            date_to date NOT NULL,
            etf_ids jsonb NOT NULL,
            row_count integer NOT NULL,
            hash text NOT NULL UNIQUE
        );

        CREATE TABLE ml.model_runs (
            id bigserial PRIMARY KEY,
            model_id bigint NOT NULL REFERENCES ml.model_registry(id),
            dataset_id bigint NOT NULL REFERENCES ml.dataset_versions(id),
            kind ml.run_kind NOT NULL,
            seed integer NOT NULL,
            started_at timestamptz NOT NULL,
            finished_at timestamptz NULL,
            status text NOT NULL,
            artifact_path text NULL,
            artifact_hash text NULL,
            params jsonb NOT NULL,
            fold_metrics jsonb NULL,
            pooled_metrics jsonb NULL
        );

        CREATE TABLE ml.predictions (
            id bigserial PRIMARY KEY,
            model_id bigint NOT NULL REFERENCES ml.model_registry(id),
            run_id bigint NULL REFERENCES ml.model_runs(id),
            etf_id bigint NOT NULL REFERENCES etf.etfs(id),
            decision_id uuid NULL REFERENCES sip.daily_decisions(id),
            as_of date NOT NULL,
            horizon_days integer NOT NULL,
            p_up numeric NULL,
            label ml.prediction_label NOT NULL,
            confidence numeric NULL,
            features jsonb NOT NULL,
            meta jsonb NOT NULL,
            created_at timestamptz NOT NULL,
            UNIQUE (model_id, etf_id, as_of, horizon_days)
        );

        CREATE TABLE ml.prediction_outcomes (
            prediction_id bigint PRIMARY KEY REFERENCES ml.predictions(id),
            resolved_on date NOT NULL,
            buy_price_paise bigint NOT NULL,
            end_price_paise bigint NOT NULL,
            forward_return numeric NOT NULL,
            actual_up boolean NOT NULL,
            correct boolean NULL
        );

        CREATE TABLE ml.model_metrics (
            id bigserial PRIMARY KEY,
            model_id bigint NOT NULL REFERENCES ml.model_registry(id),
            scope ml.metric_scope NOT NULL,
            computed_on date NOT NULL,
            n integer NOT NULL,
            accuracy numeric NULL,
            balanced_accuracy numeric NULL,
            precision numeric NULL,
            recall numeric NULL,
            f1 numeric NULL,
            roc_auc numeric NULL,
            pr_auc numeric NULL,
            brier numeric NULL,
            log_loss numeric NULL,
            confusion jsonb NOT NULL,
            calibration jsonb NOT NULL,
            decision_value numeric NULL,
            decision_value_ci jsonb NULL
        );

        CREATE TABLE ml.promotion_records (
            id bigserial PRIMARY KEY,
            model_id bigint NOT NULL REFERENCES ml.model_registry(id),
            from_mode ml.model_mode NOT NULL,
            to_mode ml.model_mode NOT NULL,
            reason text NOT NULL,
            evidence jsonb NOT NULL,
            actor ml.promotion_actor NOT NULL,
            created_at timestamptz NOT NULL
        );

        CREATE TABLE ml.jev_usage (
            date date PRIMARY KEY,
            calls integer NOT NULL,
            failures integer NOT NULL,
            input_tokens integer NOT NULL,
            cost_estimate numeric NOT NULL
        );
        """
    )
    _set_search_path(SEARCH_PATH)


def downgrade() -> None:
    op.execute(
        """
        DROP TABLE IF EXISTS ml.jev_usage;
        DROP TABLE IF EXISTS ml.promotion_records;
        DROP TABLE IF EXISTS ml.model_metrics;
        DROP TABLE IF EXISTS ml.prediction_outcomes;
        DROP TABLE IF EXISTS ml.predictions;
        DROP TABLE IF EXISTS ml.model_runs;
        DROP TABLE IF EXISTS ml.dataset_versions;
        DROP TABLE IF EXISTS ml.model_registry;
        DROP TYPE IF EXISTS ml.promotion_actor;
        DROP TYPE IF EXISTS ml.metric_scope;
        DROP TYPE IF EXISTS ml.prediction_label;
        DROP TYPE IF EXISTS ml.run_kind;
        DROP TYPE IF EXISTS ml.model_mode;
        DROP TYPE IF EXISTS ml.model_kind;
        """
    )
    _set_search_path(PREVIOUS_SEARCH_PATH)
    op.execute("DROP SCHEMA IF EXISTS ml")
