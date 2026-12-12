"""Saved India VIX and FII/DII files. A missing path does not invent a value."""

from datetime import date
from decimal import Decimal

from app.adapters.data.saved_series import read_close_series, read_flow_series, resolve_file


def test_empty_path_is_unset() -> None:
    assert resolve_file("config", "") is None
    assert read_close_series(None) is None
    assert read_flow_series(None) is None


def test_saved_files_parse_without_a_network_call(tmp_path) -> None:
    vix = tmp_path / "vix.csv"
    vix.write_text("date,close\n2024-01-02,14.5\n", encoding="utf-8")
    flows = tmp_path / "flows.csv"
    flows.write_text("date,fii_net_inr,dii_net_inr\n2024-01-02,100,-40\n", encoding="utf-8")
    assert read_close_series(resolve_file(str(tmp_path), "vix.csv")) == [(date(2024, 1, 2), Decimal("14.5"))]
    assert read_flow_series(flows) == [(date(2024, 1, 2), Decimal("100"), Decimal("-40"))]


def test_a_configured_missing_file_stays_unset(tmp_path) -> None:
    assert read_close_series(resolve_file(str(tmp_path), "missing.csv")) is None
