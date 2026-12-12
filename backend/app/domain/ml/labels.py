"""Forward labels. The last `horizon` rows stay unlabelled."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal


@dataclass(frozen=True)
class Label:
    up: bool | None
    label: str | None
    forward_return: Decimal | None


def make_labels(
    closes: list[Decimal],
    buy_prices: list[Decimal],
    *,
    horizon: int,
    threshold_pct: float,
    multiclass: bool = False,
) -> list[Label]:
    if len(closes) != len(buy_prices):
        raise ValueError("closes and buy_prices must be the same length")
    if horizon < 1:
        raise ValueError("horizon must be at least 1")
    threshold = Decimal(str(threshold_pct)) / Decimal(100)
    labels: list[Label] = []
    for index, buy in enumerate(buy_prices):
        close_now = closes[index]
        if isinstance(close_now, float) or isinstance(buy, float):
            raise TypeError("prices must not be float")
        if index + horizon >= len(closes):
            labels.append(Label(None, None, None))
            continue
        end = closes[index + horizon]
        if isinstance(end, float):
            raise TypeError("prices must not be float")
        buy_price = buy if isinstance(buy, Decimal) else Decimal(buy)
        end_price = end if isinstance(end, Decimal) else Decimal(end)
        if buy_price == 0:
            labels.append(Label(None, None, None))
            continue
        forward = end_price / buy_price - 1
        if multiclass:
            if forward > threshold:
                labels.append(Label(True, "up", forward))  # pragma: allowlist secret
            elif forward < -threshold:
                labels.append(Label(False, "down", forward))  # pragma: allowlist secret
            else:
                labels.append(Label(None, "flat", forward))
            continue
        up = forward > threshold
        labels.append(Label(up, _name(forward, threshold, up, False), forward))  # pragma: allowlist secret
    return labels


def _name(forward: Decimal, threshold: Decimal, up: bool, multiclass: bool) -> str:
    if not multiclass:
        return "up" if up else "down"
    if forward > threshold:
        return "up"
    if forward < -threshold:
        return "down"
    return "flat"
