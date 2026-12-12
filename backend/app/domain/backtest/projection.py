"""Goal projection. Pre-tax future value, then a simple equity-gains estimate."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal

from app.domain.money import inr_to_paise


@dataclass(frozen=True)
class TaxRates:
    stcg_rate: Decimal
    ltcg_rate: Decimal
    exemption_inr: Decimal
    holding_months: int
    cess_rate: Decimal


@dataclass(frozen=True)
class Projection:
    corpus_paise: int
    invested_paise: int
    curve_paise: tuple[int, ...]
    ltcg_paise: int
    stcg_paise: int
    tax_paise: int
    after_tax_paise: int


def tax_rates(group: object) -> TaxRates:
    return TaxRates(
        Decimal(str(group.stcg_rate)),
        Decimal(str(group.ltcg_rate)),
        Decimal(group.ltcg_exemption_inr),
        group.ltcg_holding_months,
        Decimal(str(group.cess_rate)),
    )


def _paise(rupees: Decimal) -> int:
    return inr_to_paise(rupees)


def _monthly_rate(cagr: Decimal) -> Decimal:
    if cagr == 0:
        return Decimal(0)
    return (Decimal(1) + cagr) ** (Decimal(1) / Decimal(12)) - Decimal(1)


def project(
    monthly_paise: int,
    years: int,
    cagr: Decimal,
    step_up: Decimal,
    tax: TaxRates,
) -> Projection:
    """Ordinary annuity. `step_up` is a fraction per year (0.1 means 10%)."""
    months = years * 12
    rate = _monthly_rate(cagr)
    monthly = Decimal(monthly_paise) / Decimal(100)
    corpus = Decimal(0)
    balance = Decimal(0)
    invested = Decimal(0)
    ltcg = Decimal(0)
    stcg = Decimal(0)
    curve: list[int] = []
    for index in range(months):
        contribution = monthly * (Decimal(1) + step_up) ** (index // 12)
        balance = balance * (Decimal(1) + rate) + contribution
        grown = contribution * (Decimal(1) + rate) ** (months - 1 - index)
        corpus += grown
        invested += contribution
        gain = grown - contribution
        if months - 1 - index > tax.holding_months:
            ltcg += gain
        else:
            stcg += gain
        curve.append(_paise(balance))
    taxable = max(Decimal(0), ltcg - tax.exemption_inr)
    tax_rupees = (tax.stcg_rate * stcg + tax.ltcg_rate * taxable) * (Decimal(1) + tax.cess_rate)
    after = corpus - tax_rupees
    return Projection(
        _paise(corpus),
        _paise(invested),
        tuple(curve),
        _paise(ltcg),
        _paise(stcg),
        _paise(tax_rupees),
        _paise(after),
    )


def required_cagr(
    monthly_paise: int,
    years: int,
    target_paise: int,
    step_up: Decimal,
    tax: TaxRates,
    *,
    after_tax: bool,
) -> Decimal:
    low = Decimal("-0.5")
    high = Decimal("2")
    for _ in range(60):
        mid = (low + high) / 2
        outcome = project(monthly_paise, years, mid, step_up, tax)
        got = outcome.after_tax_paise if after_tax else outcome.corpus_paise
        if got < target_paise:
            low = mid
        else:
            high = mid
    return ((low + high) / 2).quantize(Decimal("0.000001"), rounding=ROUND_HALF_UP)
