"""One labelled row per ETF and day, hashed so a rerun can prove it saw the same data."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from app.domain.etf.stored import StoredBar
from app.domain.ml.features import FeatureSpec, build_features
from app.domain.ml.labels import make_labels


@dataclass(frozen=True)
class Sample:
    symbol: str
    as_of: date
    features: tuple[tuple[str, float], ...]
    up: bool
    forward_return: Decimal


@dataclass(frozen=True)
class Dataset:
    feature_set_version: str
    label_spec: dict
    rows: tuple[Sample, ...]
    content_hash: str
    date_from: date | None
    date_to: date | None


def build_dataset(
    bars_by_symbol: dict[str, list[StoredBar]],
    *,
    spec: FeatureSpec,
    horizon: int,
    threshold_pct: float,
    multiclass: bool = False,
    vix: list[tuple[date, Decimal]] | None = None,
    flows: list[tuple[date, Decimal, Decimal]] | None = None,
) -> Dataset:
    samples: list[Sample] = []
    for symbol in sorted(bars_by_symbol):
        ordered = sorted(bars_by_symbol[symbol], key=lambda bar: bar.trading_date)
        feature_rows = build_features(ordered, spec=spec, vix=vix, flows=flows)
        closes = [bar.close for bar in ordered]
        labels = make_labels(
            closes, closes, horizon=horizon, threshold_pct=threshold_pct, multiclass=multiclass
        )
        for feature_row, label in zip(feature_rows, labels, strict=True):
            if not feature_row.complete or label.up is None or label.forward_return is None:
                continue
            features = tuple(sorted((key, value) for key, value in feature_row.values.items() if value is not None))
            samples.append(Sample(symbol, feature_row.trading_date, features, label.up, label.forward_return))
    samples.sort(key=lambda row: (row.symbol, row.as_of))
    label_spec = {"horizon": horizon, "threshold_pct": threshold_pct, "multiclass": multiclass}
    return Dataset(
        feature_set_version=spec.version,
        label_spec=label_spec,
        rows=tuple(samples),
        content_hash=_hash(spec.version, label_spec, samples),
        date_from=samples[0].as_of if samples else None,
        date_to=samples[-1].as_of if samples else None,
    )


def _hash(version: str, label_spec: dict, rows: list[Sample]) -> str:
    payload = {
        "feature_set_version": version,
        "label_spec": label_spec,
        "rows": [
            {
                "as_of": row.as_of.isoformat(),
                "features": [[key, value] for key, value in row.features],
                "forward_return": format(row.forward_return, "f"),
                "symbol": row.symbol,
                "up": row.up,
            }
            for row in rows
        ],
    }
    raw = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(raw).hexdigest()
