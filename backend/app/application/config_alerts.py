"""Human-readable config change text for Telegram / Discord / email."""

from __future__ import annotations

import json
from typing import Any


def _value(value: Any) -> str:
    if value is None:
        return "null"
    if isinstance(value, (dict, list)):
        return json.dumps(value, default=str, separators=(",", ":"))
    return str(value)


def format_config_change_message(version: object, *, max_len: int = 2000) -> str:
    version_id = getattr(version, "id", "?")
    actor = getattr(version, "actor", "unknown")
    reason = getattr(version, "reason", None)
    rolled_back_from = getattr(version, "rolled_back_from", None)
    diff = getattr(version, "diff", None) or {}

    lines = [f"config version {version_id} by {actor}"]
    if reason:
        lines.append(f"reason: {reason}")
    if rolled_back_from is not None:
        lines.append(f"rollback from: {rolled_back_from}")
    if not diff:
        lines.append("changes: (none)")
    else:
        lines.append("changes:")
        for path in sorted(diff):
            change = diff[path]
            if isinstance(change, dict) and "old" in change and "new" in change:
                lines.append(f"  {path}: {_value(change['old'])} -> {_value(change['new'])}")
            else:
                lines.append(f"  {path}: {_value(change)}")

    rule = "─" * 40
    # Discord parses * as markdown; use a plain rule instead.
    text = "\n".join([rule, *lines, rule])
    if len(text) > max_len:
        return text[: max_len - 3] + "..."
    return text
