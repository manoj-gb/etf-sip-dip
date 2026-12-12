"""Hash-addressed model files. The same bytes always land on the same path."""

from __future__ import annotations

import hashlib
from pathlib import Path


def write_artifact(directory: Path, payload: bytes) -> tuple[Path, str]:
    digest = hashlib.sha256(payload).hexdigest()
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / f"{digest}.joblib"
    if not path.exists():
        path.write_bytes(payload)
    return path, digest
