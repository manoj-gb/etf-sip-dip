"""Encrypt broker tokens at rest. The key never leaves the environment."""

from __future__ import annotations

import base64
import hashlib
from datetime import datetime

from cryptography.fernet import Fernet

from app.domain.records import StoredSecret


def fernet_for(secret_key: str) -> Fernet:
    derived = base64.urlsafe_b64encode(hashlib.sha256(secret_key.encode()).digest())
    return Fernet(derived)


class SecretStore:
    def __init__(self, repo: object, secret_key: str) -> None:
        self._repo = repo
        self._fernet = fernet_for(secret_key)

    async def put(self, name: str, value: str, *, updated_at: datetime, expires_at: datetime | None = None) -> None:
        ciphertext = self._fernet.encrypt(value.encode())
        await self._repo.upsert(
            StoredSecret(name=name, ciphertext=ciphertext, updated_at=updated_at, expires_at=expires_at)
        )

    async def get(self, name: str) -> str | None:
        row = await self._repo.get(name)
        if row is None:
            return None
        return self._fernet.decrypt(row.ciphertext).decode()
