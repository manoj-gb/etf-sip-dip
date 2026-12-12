"""Schema layout rules from ADR-007. No database needed."""

import importlib.util
import re
from pathlib import Path

VERSIONS = Path(__file__).resolve().parents[2] / "app" / "adapters" / "db" / "migrations" / "versions"
CREATE = re.compile(
    r"CREATE\s+(?:UNIQUE\s+)?(TABLE|TYPE|VIEW|MATERIALIZED VIEW|FUNCTION|INDEX)\s+(?:IF NOT EXISTS\s+)?(\S+)", re.I
)
ALLOWED = {"app", "etf", "sip", "ml", "backtest", "margin", "strategy"}


def _layout():
    spec = importlib.util.spec_from_file_location("m0004", VERSIONS / "0004_schemas.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _created(prefix_ok) -> list[tuple[str, str, str]]:
    found = []
    for path in sorted(VERSIONS.glob("*.py")):
        if not prefix_ok(path.name):
            continue
        for kind, name in CREATE.findall(path.read_text(encoding="utf-8")):
            found.append((path.name, kind.upper(), name.split("(")[0].strip(";,")))
    return found


def test_every_object_made_before_0004_is_assigned_a_schema() -> None:
    layout = _layout()
    mapped = {
        "TABLE": {name for names in layout.TABLES.values() for name in names},
        "TYPE": {name for names in layout.TYPES.values() for name in names},
        "VIEW": {name for names in layout.VIEWS.values() for name in names},
        "MATERIALIZED VIEW": {name for names in layout.MATERIALIZED_VIEWS.values() for name in names},
        "FUNCTION": {name.split("(")[0] for names in layout.FUNCTIONS.values() for name in names},
    }
    missing = [
        (file, kind, name)
        for file, kind, name in _created(lambda f: f < "0004")
        if kind in mapped and name not in mapped[kind]
    ]
    assert missing == []


def test_table_names_are_unique_across_schemas() -> None:
    layout = _layout()
    names = [name for tables in layout.TABLES.values() for name in tables]
    assert len(names) == len(set(names))


def test_migrations_after_0004_write_the_schema_out() -> None:
    bare = [
        (file, kind, name)
        for file, kind, name in _created(lambda f: f > "0004")
        if kind in {"TABLE", "TYPE", "VIEW", "MATERIALIZED VIEW", "FUNCTION"}
        and (name.split(".")[0] not in ALLOWED or "." not in name)
    ]
    assert bare == []
