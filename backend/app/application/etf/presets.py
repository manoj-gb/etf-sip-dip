"""Built-in screens. They can be renamed only by replacing the seed; deletes are refused.

Category filters use the exchange's own ETF Underlying value. Cap size is the
exchange Underlying Key (for example "Nifty Smallcap 250"), matched by search.
"""

from __future__ import annotations

_LIQUID = [
    {"metric": "expense_ratio_pct", "max": 0.3},
    {"metric": "avg_traded_value_3m", "min": 10000000},
]


def builtin_presets(cap_terms: list[str] | None = None) -> tuple[dict, ...]:
    """Screens whose search text is the exchange Underlying Key, not a private symbol list."""
    terms = cap_terms if cap_terms is not None else ["Smallcap", "Midcap"]
    screens: list[dict] = [
        {
            "name": "Low-cost index",
            "filters": {"categories": ["EQUITY"], "filters": [{"metric": "expense_ratio_pct", "max": 0.3}]},
            "sort": {"metric": "expense_ratio_pct", "dir": "asc"},
        }
    ]
    for term in terms:
        screens.append(
            {
                "name": f"Liquid {term.lower()}",
                "filters": {"search": term, "categories": ["EQUITY"], "filters": list(_LIQUID)},
                "sort": {"metric": "avg_traded_value_3m", "dir": "desc"},
            }
        )
    screens.append(
        {
            "name": "Low tracking error",
            "filters": {"categories": [], "filters": [{"metric": "tracking_error", "max": 1}]},
            "sort": {"metric": "tracking_error", "dir": "asc"},
        }
    )
    return tuple(screens)


PRESETS: tuple[dict, ...] = builtin_presets()
