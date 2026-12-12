"""Tunable values live in config, not in code. Fails when a literal URL or time zone appears in app/."""

import re
from pathlib import Path

APP = Path(__file__).resolve().parents[2] / "app"

# file (relative to app/) -> reason a literal is allowed there
ALLOWED = {
    "config/models/__init__.py": "defaults for the config groups are the first config layer",
    "adapters/notify/channels.py": "Telegram's public API host is a fixed protocol endpoint",
}
LITERAL = re.compile(r"https?://[^\s\"')]+|Asia/Kolkata")


def test_no_urls_or_time_zones_outside_config_defaults() -> None:
    offenders = []
    for path in APP.rglob("*.py"):
        relative = path.relative_to(APP).as_posix()
        if relative in ALLOWED:
            continue
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
            if LITERAL.search(line) and not line.lstrip().startswith(("#", '"""')):
                offenders.append(f"{relative}:{number}")
    assert offenders == []
