"""Target weights, tilt toward underweight ETFs, and whole-paise splits."""

from __future__ import annotations

from decimal import ROUND_DOWN, Decimal

from app.domain.sip.state import Leg


def split_by_weight(amount: int, weights: list[tuple[str, Decimal]]) -> dict[str, int]:
    shares = {symbol: 0 for symbol, _weight in weights}
    total_weight = sum((weight for _symbol, weight in weights), Decimal(0))
    if amount <= 0 or total_weight <= 0:
        return shares
    exact = [(symbol, Decimal(amount) * weight / total_weight) for symbol, weight in weights]
    for symbol, value in exact:
        shares[symbol] = int(value.to_integral_value(ROUND_DOWN))
    leftover = amount - sum(shares.values())
    ranked = sorted(exact, key=lambda item: item[1] - Decimal(shares[item[0]]), reverse=True)
    for symbol, _value in ranked[:leftover]:
        shares[symbol] += 1
    return shares


def effective_weights(legs: list[Leg], tilt: Decimal, tolerance: Decimal) -> list[tuple[str, Decimal]]:
    held = sum(leg.holding_paise for leg in legs)
    raw: list[tuple[str, Decimal]] = []
    for leg in legs:
        actual = Decimal(leg.holding_paise) / Decimal(held) if held else Decimal(0)
        target = leg.target_weight
        if abs(target - actual) > tolerance:
            weight = target + tilt * max(Decimal(0), target - actual)
        else:
            weight = target
        weight = min(max(weight, leg.min_weight), leg.max_weight)
        raw.append((leg.symbol, weight))
    total = sum((weight for _symbol, weight in raw), Decimal(0))
    if total == 0:
        return raw
    return [(symbol, weight / total) for symbol, weight in raw]
