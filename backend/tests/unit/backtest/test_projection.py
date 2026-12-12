"""Projection fixtures from specs/005-backtest-projection/research.md."""

from decimal import Decimal

from app.config.models import AppConfig
from app.domain.backtest.projection import project, required_cagr, tax_rates
from app.domain.money import inr_to_paise, paise_to_inr

MONTHLY = inr_to_paise(20000)
TAX = tax_rates(AppConfig().backtest.tax)


def _rupees(paise: int) -> Decimal:
    return paise_to_inr(paise).quantize(Decimal("1"))


def test_pretax_corpus_matches_the_research_table() -> None:
    expected = {
        Decimal("0.12"): Decimal(4438601),
        Decimal("0.18"): Decimal(6096924),
        Decimal("0.25"): Decimal(8858339),
        Decimal("0.40"): Decimal(19640816),
    }
    for cagr, rupees in expected.items():
        outcome = project(MONTHLY, 10, cagr, Decimal(0), TAX)
        assert abs(_rupees(outcome.corpus_paise) - rupees) <= 1


def test_twelve_percent_after_tax_matches_the_fixture() -> None:
    outcome = project(MONTHLY, 10, Decimal("0.12"), Decimal(0), TAX)
    assert abs(_rupees(outcome.after_tax_paise) - Decimal(4188637)) <= 1
    assert abs(_rupees(outcome.tax_paise) - Decimal(249964)) <= 1
    assert _rupees(outcome.invested_paise) == Decimal(2400000)


def test_three_crore_needs_about_48_point_2_percent() -> None:
    target = inr_to_paise(30_000_000)
    rate = required_cagr(MONTHLY, 10, target, Decimal(0), TAX, after_tax=False)
    assert abs(rate - Decimal("0.4815")) < Decimal("0.0002")


def test_step_up_increases_the_corpus() -> None:
    flat = project(MONTHLY, 10, Decimal("0.12"), Decimal(0), TAX)
    stepped = project(MONTHLY, 10, Decimal("0.12"), Decimal("0.10"), TAX)
    assert stepped.corpus_paise > flat.corpus_paise
    assert stepped.invested_paise > flat.invested_paise
