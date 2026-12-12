"""Group tables into schemas: app, etf, sip. See ADR-007.

Revision ID: 0004_schemas
Revises: 0003_sip_engine
Create Date: 2026-12-12

Existing data and foreign keys stay. ALTER ... SET SCHEMA moves each object, with its indexes
and owned sequences. The database default search_path is set so the SQL in the code keeps using
bare table names. alembic_version stays in public.
"""

from alembic import op

revision = "0004_schemas"
down_revision = "0003_sip_engine"
branch_labels = None
depends_on = None

# One schema per feature area. Table names stay unique across schemas, because the app finds
# them through search_path. New migrations create objects with the schema written out.
SCHEMAS = ("app", "etf", "sip")
SEARCH_PATH = "app, etf, sip, public"

TABLES = {
    "app": (
        "config_versions",
        "audit_events",
        "job_runs",
        "trading_calendar",
        "provider_status",
        "login_attempts",
        "encrypted_secrets",
    ),
    "etf": (
        "indices",
        "etfs",
        "etf_daily_bars",
        "etf_inav",
        "etf_fundamentals",
        "index_daily",
        "etf_metric_snapshots",
        "saved_screens",
        "ingest_runs",
        "basket_draft",
    ),
    "sip": (
        "broker_cost_schedules",
        "sip_plans",
        "plan_allocations",
        "month_states",
        "carry_buckets",
        "daily_decisions",
        "orders",
        "fills",
        "charges",
        "lots",
        "cash_ledger",
        "paper_state",
    ),
}
TYPES = {
    "app": ("job_status", "calendar_source", "provider_kind", "breaker_state"),
    "sip": ("sip_plan_status", "decision_verdict", "replay_status", "order_status", "cash_entry_type"),
}
FUNCTIONS = {"app": ("audit_events_immutable()",)}
VIEWS = {"sip": ("holdings",)}
MATERIALIZED_VIEWS = {"etf": ("etf_metrics_latest",)}


def _statements(to_schema: bool) -> list[str]:
    statements: list[str] = []
    for schema, names in TYPES.items():
        for name in names:
            src, dst = ("public", schema) if to_schema else (schema, "public")
            statements.append(f"ALTER TYPE {src}.{name} SET SCHEMA {dst}")
    for schema, names in FUNCTIONS.items():
        for name in names:
            src, dst = ("public", schema) if to_schema else (schema, "public")
            statements.append(f"ALTER FUNCTION {src}.{name} SET SCHEMA {dst}")
    for schema, names in TABLES.items():
        for name in names:
            src, dst = ("public", schema) if to_schema else (schema, "public")
            statements.append(f"ALTER TABLE {src}.{name} SET SCHEMA {dst}")
    for schema, names in VIEWS.items():
        for name in names:
            src, dst = ("public", schema) if to_schema else (schema, "public")
            statements.append(f"ALTER VIEW {src}.{name} SET SCHEMA {dst}")
    for schema, names in MATERIALIZED_VIEWS.items():
        for name in names:
            src, dst = ("public", schema) if to_schema else (schema, "public")
            statements.append(f"ALTER MATERIALIZED VIEW {src}.{name} SET SCHEMA {dst}")
    return statements


def upgrade() -> None:
    for schema in SCHEMAS:
        op.execute(f"CREATE SCHEMA IF NOT EXISTS {schema}")
    for statement in _statements(to_schema=True):
        op.execute(statement)
    op.execute(
        "DO $$ BEGIN EXECUTE format('ALTER DATABASE %I SET search_path = "
        + SEARCH_PATH
        + "', current_database()); END $$"
    )


def downgrade() -> None:
    op.execute(
        "DO $$ BEGIN EXECUTE format('ALTER DATABASE %I RESET search_path', current_database()); END $$"
    )
    for statement in _statements(to_schema=False):
        op.execute(statement)
    for schema in reversed(SCHEMAS):
        op.execute(f"DROP SCHEMA IF EXISTS {schema}")
