"""Strip configured secret patterns before logs or audit writes."""

from __future__ import annotations

_KEY_PATTERNS: tuple[str, ...] = ("password", "secret", "token", "api_key", "authorization")
_SECRET_VALUES: set[str] = set()
REDACTED = "***"


def configure_redaction(patterns: list[str], secret_values: list[str]) -> None:
    global _KEY_PATTERNS
    _KEY_PATTERNS = tuple(p.lower() for p in patterns)
    _SECRET_VALUES.clear()
    for value in secret_values:
        if value and len(value) >= 4:
            _SECRET_VALUES.add(value)


def _key_matches(key: str) -> bool:
    lowered = key.lower()
    return any(pattern in lowered for pattern in _KEY_PATTERNS)


def redact(value: object) -> object:
    if isinstance(value, dict):
        cleaned: dict[object, object] = {}
        for key, item in value.items():
            if isinstance(key, str) and _key_matches(key):
                cleaned[key] = REDACTED
            else:
                cleaned[key] = redact(item)
        return cleaned
    if isinstance(value, list):
        return [redact(item) for item in value]
    if isinstance(value, str):
        out = value
        for secret in _SECRET_VALUES:
            if secret in out:
                out = out.replace(secret, REDACTED)
        return out
    return value


def strip_secret_keys(value: object) -> object:
    if isinstance(value, dict):
        return {
            key: strip_secret_keys(item)
            for key, item in value.items()
            if not (isinstance(key, str) and _key_matches(key))
        }
    if isinstance(value, list):
        return [strip_secret_keys(item) for item in value]
    return value
