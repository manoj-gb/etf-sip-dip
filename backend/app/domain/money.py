"""Integer-paise money helpers. Floats are rejected."""

from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal

PAISE_PER_INR = 100


def inr_to_paise(amount: Decimal | int | str) -> int:
    if isinstance(amount, float):
        raise TypeError("money must not be float")
    value = amount if isinstance(amount, Decimal) else Decimal(str(amount))
    paise = (value * PAISE_PER_INR).quantize(Decimal("1"), rounding=ROUND_HALF_UP)
    return int(paise)


def paise_to_inr(paise: int) -> Decimal:
    if isinstance(paise, float):
        raise TypeError("money must not be float")
    return (Decimal(int(paise)) / PAISE_PER_INR).quantize(Decimal("0.01"))
