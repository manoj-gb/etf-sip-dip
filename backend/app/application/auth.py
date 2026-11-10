"""Single-user sessions. Argon2id, idle and absolute timeouts, lockout, optional TOTP."""

from __future__ import annotations

from datetime import datetime, timedelta

import pyotp
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from itsdangerous import BadSignature, URLSafeSerializer


class AuthFailed(Exception):
    def __init__(self, code: str) -> None:
        self.code = code
        super().__init__(code)


class LoginGuard:
    def __init__(self, clock: object, per_min: int, failures: int, lockout_minutes: int) -> None:
        self.clock = clock
        self.per_min = per_min
        self.failures = failures
        self.lockout_minutes = lockout_minutes
        self._attempts: dict[str, list[datetime]] = {}
        self._consecutive: dict[str, int] = {}
        self._locked_until: dict[str, datetime] = {}

    def check(self, ip: str) -> None:
        now = self.clock.now_utc()
        locked = self._locked_until.get(ip)
        if locked is not None and now < locked:
            raise AuthFailed("locked")
        recent = [item for item in self._attempts.get(ip, []) if (now - item).total_seconds() < 60]
        self._attempts[ip] = recent
        if len(recent) >= self.per_min:
            raise AuthFailed("rate_limited")

    def record(self, ip: str, success: bool) -> datetime | None:
        now = self.clock.now_utc()
        self._attempts.setdefault(ip, []).append(now)
        if success:
            self._consecutive[ip] = 0
            self._locked_until.pop(ip, None)
            return None
        count = self._consecutive.get(ip, 0) + 1
        if count >= self.failures:
            until = now + timedelta(minutes=self.lockout_minutes)
            self._locked_until[ip] = until
            self._consecutive[ip] = 0
            return until
        self._consecutive[ip] = count
        return None

    def locked_until(self, ip: str) -> datetime | None:
        return self._locked_until.get(ip)


class AuthService:
    def __init__(
        self,
        settings: object,
        config_service: object,
        clock: object,
        login_repo: object,
        hasher: PasswordHasher | None = None,
    ) -> None:
        self._settings = settings
        self._config = config_service
        self._clock = clock
        self._login_repo = login_repo
        self._hasher = hasher or PasswordHasher()
        self._admin_hash = self._hasher.hash(settings.admin_password)
        self._viewer_hash = (
            self._hasher.hash(settings.viewer_password) if settings.viewer_password else None
        )
        self._serializer = URLSafeSerializer(settings.app_secret_key, salt="insider-session")
        self.guard = LoginGuard(clock, per_min=5, failures=5, lockout_minutes=15)

    def _apply_limits(self, cfg: object) -> None:
        self.guard.per_min = cfg.ratelimit.api.login_per_min
        self.guard.failures = cfg.ratelimit.lockout.failures
        self.guard.lockout_minutes = cfg.ratelimit.lockout.minutes

    def _role(self, password: str, cfg: object) -> str | None:
        try:
            self._hasher.verify(self._admin_hash, password)
            return "owner"
        except VerifyMismatchError:
            pass
        if cfg.auth.viewer_enabled and self._viewer_hash is not None:
            try:
                self._hasher.verify(self._viewer_hash, password)
                return "viewer"
            except VerifyMismatchError:
                return None
        return None

    async def login(self, password: str, totp: str | None, ip: str) -> tuple[str, str]:
        cfg = await self._config.effective()
        self._apply_limits(cfg)
        self.guard.check(ip)
        role = self._role(password, cfg)
        totp_ok = True
        if cfg.auth.totp_enabled:
            if not totp or not self._settings.totp_secret:
                totp_ok = False
            else:
                totp_ok = pyotp.TOTP(self._settings.totp_secret).verify(
                totp, valid_window=1, for_time=self._clock.now_utc()
            )
        success = role is not None and totp_ok
        locked_until = self.guard.record(ip, success)
        await self._login_repo.add(
            ts=self._clock.now_utc(),
            ip=ip,
            success=success,
            locked_until=locked_until,
        )
        if not success or role is None:
            raise AuthFailed("invalid")
        return role, self.issue(role)

    def issue(self, role: str) -> str:
        now = self._clock.now_utc().isoformat()
        return self._serializer.dumps({"role": role, "iat": now, "last": now})

    async def principal(self, token: str) -> dict:
        cfg = await self._config.effective()
        try:
            data = self._serializer.loads(token)
        except BadSignature as exc:
            raise AuthFailed("invalid") from exc
        now = self._clock.now_utc()
        issued = datetime.fromisoformat(data["iat"])
        last = datetime.fromisoformat(data["last"])
        if now - issued > timedelta(hours=cfg.auth.session_absolute_hours):
            raise AuthFailed("absolute")
        if now - last > timedelta(minutes=cfg.auth.session_idle_min):
            raise AuthFailed("idle")
        return data

    def touch(self, data: dict) -> str:
        data = dict(data)
        data["last"] = self._clock.now_utc().isoformat()
        return self._serializer.dumps(data)
