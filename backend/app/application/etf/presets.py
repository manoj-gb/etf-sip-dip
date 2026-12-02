"""Built-in screens. They can be renamed only by replacing the seed; deletes are refused.

Category filters use the exchange's own ETF Underlying value. Cap size is the
exchange Underlying Key (for example "Nifty Smallcap 250"), matched by search.
"""

from __future__ import annotations

PRESETS: tuple[dict, ...] = (
    {
        "name": "Low-cost index",
        "filters": {"categories": ["EQUITY"], "filters": [{"metric": "expense_ratio_pct", "max": 0.3}]},
        "sort": {"metric": "expense_ratio_pct", "dir": "asc"},
    },
    {
        "name": "Liquid smallcap",
        "filters": {
            "search": "Smallcap",
            "categories": ["EQUITY"],
            "filters": [
                {"metric": "expense_ratio_pct", "max": 0.3},
                {"metric": "avg_traded_value_3m", "min": 10000000},
            ],
        },
        "sort": {"metric": "avg_traded_value_3m", "dir": "desc"},
    },
    {
        "name": "Low tracking error",
        "filters": {"categories": [], "filters": [{"metric": "tracking_error", "max": 1}]},
        "sort": {"metric": "tracking_error", "dir": "asc"},
    },
)
