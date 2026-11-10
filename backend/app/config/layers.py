"""Deep-merge config layers and compute a field-level diff."""

from __future__ import annotations

import copy
from pathlib import Path

import yaml


def deep_merge(base: dict, override: dict) -> dict:
    merged = copy.deepcopy(base)
    for key, value in override.items():
        if key in merged and isinstance(merged[key], dict) and isinstance(value, dict):
            merged[key] = deep_merge(merged[key], value)
        else:
            merged[key] = copy.deepcopy(value)
    return merged


def dict_diff(old: dict, new: dict, prefix: str = "") -> dict:
    diff: dict = {}
    for key in sorted(set(old) | set(new)):
        path = f"{prefix}.{key}" if prefix else str(key)
        if key not in old and isinstance(new[key], dict):
            diff.update(dict_diff({}, new[key], path))
        elif key not in new and isinstance(old[key], dict):
            diff.update(dict_diff(old[key], {}, path))
        elif key not in old:
            diff[path] = {"old": None, "new": new[key]}
        elif key not in new:
            diff[path] = {"old": old[key], "new": None}
        elif isinstance(old[key], dict) and isinstance(new[key], dict):
            diff.update(dict_diff(old[key], new[key], path))
        elif old[key] != new[key]:
            diff[path] = {"old": old[key], "new": new[key]}
    return diff


def load_yaml_dir(directory: Path) -> dict:
    """Load config/config.yaml. Top-level keys are the config groups."""
    if not directory.exists():
        return {}
    path = directory / "config.yaml" if directory.is_dir() else directory
    if not path.exists():
        return {}
    payload = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    if not isinstance(payload, dict):
        raise ValueError(f"{path.name} must be a mapping of config groups")
    return payload
