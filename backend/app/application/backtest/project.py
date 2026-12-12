"""Goal projection from the backtest config group's tax rates."""

from __future__ import annotations

from decimal import Decimal

from app.application.backtest.present import PAST_PERFORMANCE, TAX_LIMITS, money
from app.domain.backtest.projection import project, required_cagr, tax_rates
from app.domain.money import inr_to_paise


def build_projection(
    cfg,
    *,
    monthly_inr: int,
    years: int,
    scenarios: list[float],
    step_up_pct: float,
    target_inr: int | None,
) -> dict:
    tax = tax_rates(cfg.backtest.tax)
    step = Decimal(str(step_up_pct)) / Decimal(100)
    monthly = inr_to_paise(monthly_inr)
    rows = []
    for raw in scenarios:
        cagr = Decimal(str(raw))
        outcome = project(monthly, years, cagr, step, tax)
        rows.append(
            {
                "cagr": float(cagr),
                "corpus_inr": money(outcome.corpus_paise),
                "curve": [
                    {"month": index + 1, "corpus_inr": money(value)}
                    for index, value in enumerate(outcome.curve_paise)
                ],
                "after_tax": {
                    "corpus_inr": money(outcome.after_tax_paise),
                    "tax_inr": money(outcome.tax_paise),
                    "ltcg_inr": money(outcome.ltcg_paise),
                    "stcg_inr": money(outcome.stcg_paise),
                },
            }
        )
    required = None
    required_after = None
    if target_inr is not None:
        target = inr_to_paise(target_inr)
        required = float(required_cagr(monthly, years, target, step, tax, after_tax=False))
        required_after = float(required_cagr(monthly, years, target, step, tax, after_tax=True))
    invested = money(project(monthly, years, Decimal(0), step, tax).invested_paise)
    return {
        "invested_inr": invested,
        "scenarios": rows,
        "required_cagr_for_target": required,
        "required_cagr_after_tax_for_target": required_after,
        "disclaimer": f"{PAST_PERFORMANCE} {TAX_LIMITS}",
    }
