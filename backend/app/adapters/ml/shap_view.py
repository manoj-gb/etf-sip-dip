"""Tree SHAP when the optional ml-explain extra is installed. Otherwise the caller permutes."""

from __future__ import annotations

import numpy as np


def shap_contributions(blob: dict, features: dict, top_n: int) -> list[dict] | None:
    estimator = blob.get("estimator")
    columns = blob.get("columns")
    if estimator is None or not columns or estimator.__class__.__name__ == "Pipeline":
        return None
    try:
        import shap
    except ImportError:
        return None
    row = np.empty((1, len(columns)), dtype=float)
    for index, name in enumerate(columns):
        value = features.get(name)
        row[0, index] = np.nan if value is None else float(value)
    try:
        values = shap.TreeExplainer(estimator).shap_values(row)
    except Exception:
        return None
    vector = _vector(values)
    if vector is None or len(vector) != len(columns):
        return None
    ranked = [
        {"feature": name, "value": features.get(name), "contribution": float(vector[index])}
        for index, name in enumerate(columns)
        if name in features
    ]
    ranked.sort(key=lambda item: abs(item["contribution"]), reverse=True)
    return ranked[:top_n]


def _vector(values) -> list[float] | None:
    if isinstance(values, list):
        values = values[-1]
    array = np.asarray(values, dtype=float)
    if array.ndim == 2:
        return array[0].tolist()
    if array.ndim == 1:
        return array.tolist()
    return None
