"""TypeSafe System One over HTTP. A failed or over-budget call abstains.

The request shape is the documented `POST /v1/systemone` Choice question.
Tests replay a saved response and do not call the network.
"""

from __future__ import annotations

import asyncio
import random
from collections.abc import Awaitable, Callable
from decimal import Decimal

import httpx

from app.core.resilience.breaker import BreakerPolicy, CircuitBreaker, CircuitOpen
from app.core.resilience.call import protected_call
from app.core.resilience.ratelimit import RateLimited, TokenBucket
from app.domain.ml.ports import Prediction

_MILLION = Decimal(1000000)


class JevService:
    def __init__(
        self,
        *,
        api_key: str,
        config,
        repo,
        clock,
        notifier,
        transport: httpx.AsyncBaseTransport | None = None,
        sleep: Callable[[float], Awaitable[None]] | None = None,
    ) -> None:
        self._api_key = api_key.strip()
        self._config = config
        self._repo = repo
        self._clock = clock
        self._notifier = notifier
        self._transport = transport
        self._sleep = sleep or asyncio.sleep
        self._limiter: TokenBucket | None = None
        self._breaker: CircuitBreaker | None = None

    async def predict(self, features: dict) -> Prediction:
        if features.get("complete") is not True:
            return _abstain("incomplete")
        if not self._api_key:
            return _abstain("no_key")
        cfg = await self._config.effective()
        day = self._clock.today_ist().isoformat()
        if self._repo.jev_usage(day)["calls"] >= cfg.ml.jev_daily_call_budget:
            return _abstain("budget")
        self._repo.add_jev_call(day)
        try:
            response = await self._post(cfg, features)
        except (CircuitOpen, RateLimited):
            self._repo.add_jev_failure(day)
            await self._notifier.send("error", "Jev skipped: limit or circuit open")
            return _abstain("circuit_open")
        except Exception:
            self._repo.add_jev_failure(day)
            await self._notifier.send("error", "Jev request failed")
            return _abstain("error")
        return await self._read(cfg, day, response, record=True)

    async def quote(self, features: dict) -> Prediction:
        """One unscored look for a preview. No budget, failure, breaker, or alert."""
        if features.get("complete") is not True:
            return _abstain("incomplete")
        if not self._api_key:
            return _abstain("no_key")
        cfg = await self._config.effective()
        day = self._clock.today_ist().isoformat()
        if self._repo.jev_usage(day)["calls"] >= cfg.ml.jev_daily_call_budget:
            return _abstain("budget")
        try:
            response = await self._post_once(cfg, features)
        except Exception:
            return _abstain("error")
        return await self._read(cfg, day, response, record=False)

    async def _post_once(self, cfg, features: dict) -> httpx.Response:
        timeout = cfg.resilience.timeout_sec.default
        client_kwargs: dict = {"base_url": cfg.ml.jev_base_url, "timeout": timeout}
        if self._transport is not None:
            client_kwargs["transport"] = self._transport
        async with httpx.AsyncClient(**client_kwargs) as client:
            response = await client.post(
                "/v1/systemone",
                json=_payload(cfg, features),
                headers={"Authorization": f"Bearer {self._api_key}"},
            )
            response.raise_for_status()
            return response

    async def _post(self, cfg, features: dict) -> httpx.Response:
        resilience = cfg.resilience
        limit = cfg.ratelimit.providers.get("jev")
        per_sec = 2 if limit is None else limit.per_sec
        burst = 10 if limit is None else limit.burst
        if self._limiter is None:
            self._limiter = TokenBucket(per_sec, burst, self._clock)
            policy = resilience.breaker
            self._breaker = CircuitBreaker(
                "jev",
                BreakerPolicy(policy.failure_threshold, policy.window_sec, policy.cooldown_sec, policy.probe_calls),
                self._clock,
            )
        timeout = resilience.timeout_sec.default
        body = _payload(cfg, features)

        client_kwargs: dict = {"base_url": cfg.ml.jev_base_url, "timeout": timeout}
        if self._transport is not None:
            client_kwargs["transport"] = self._transport
        async with httpx.AsyncClient(**client_kwargs) as client:

            async def operation() -> httpx.Response:
                response = await client.post(
                    "/v1/systemone",
                    json=body,
                    headers={"Authorization": f"Bearer {self._api_key}"},
                )
                response.raise_for_status()
                return response

            assert self._limiter is not None and self._breaker is not None
            sent = await protected_call(
                operation,
                limiter=self._limiter,
                breaker=self._breaker,
                timeout_sec=timeout,
                safe_retry=True,
                max_attempts=resilience.retry.max_attempts,
                backoff_base_ms=resilience.retry.backoff_base_ms,
                backoff_max_ms=resilience.retry.backoff_max_ms,
                rng=random.Random(0),
                sleep=self._sleep,
            )
        assert isinstance(sent, httpx.Response)
        return sent

    async def _read(self, cfg, day: str, response: httpx.Response, *, record: bool) -> Prediction:
        payload = response.json()
        served = str(payload.get("model") or "")
        tokens = int(payload.get("usage", {}).get("input_tokens") or 0)
        rate = Decimal(str(cfg.ml.jev_inr_per_million_input_tokens))
        cost = (Decimal(tokens) * rate / _MILLION).quantize(Decimal("0.0001"))
        if record:
            self._repo.add_jev_tokens(day, tokens, served, format(cost, "f"))
        answer = payload.get("answers", {}).get("direction", {})
        probabilities = answer.get("probabilities") or {}
        request_id = response.headers.get("x-typesafe-request-id")
        meta = {"request_id": request_id, "model": served, "probabilities": probabilities}
        if not record:
            meta["input_tokens"] = tokens
            meta["cost_inr"] = format(cost, "f")
            meta["accounted"] = False
        if served != cfg.ml.jev_model:
            if record:
                await self._notifier.send("error", f"Jev served {served}, pinned model is {cfg.ml.jev_model}")
            return _abstain("version_mismatch", meta)
        try:
            confidence = float(answer["confidence"])
            p_up = float(probabilities["up"])
            label = str(answer["choice"])
        except (KeyError, TypeError, ValueError):
            if record:
                self._repo.add_jev_failure(day)
            return _abstain("bad_response", meta)
        if confidence < cfg.ml.jev_min_confidence:
            return _abstain("low_confidence", meta)
        return Prediction(p_up=p_up, label=label, confidence=confidence, abstain=False, meta=meta)


def _payload(cfg, features: dict) -> dict:
    state = {_label(name): value for name, value in features.items() if name != "complete" and value is not None}
    return {
        "model": cfg.ml.jev_model,
        "state": state,
        "questions": {
            "direction": {
                "type": "choice",
                "instructions": (
                    f"Over the next {cfg.ml.horizon_days} trading days will this ETF close above today's price?"
                ),
                "criteria": {
                    "up": f"The close is more than {cfg.ml.label_threshold_pct} percent above today's price.",
                    "flat": f"The close stays within {cfg.ml.label_threshold_pct} percent of today's price.",
                    "down": f"The close is more than {cfg.ml.label_threshold_pct} percent below today's price.",
                },
            }
        },
    }


def usage_view(repo, cfg, day: str) -> dict:
    row = repo.jev_usage(day)
    budget = cfg.ml.jev_daily_call_budget
    return {
        "date": day,
        "calls": row["calls"],
        "failures": row["failures"],
        "budget": budget,
        "remaining": max(0, budget - row["calls"]),
        "input_tokens": row["input_tokens"],
        "cost_estimate": row["cost_inr"],
        "versions": list(row["versions"]),
    }


def _abstain(reason: str, meta: dict | None = None) -> Prediction:
    return Prediction(
        p_up=None,
        label="abstain",
        confidence=None,
        abstain=True,
        meta={"reason": reason, **(meta or {})},
    )


def _label(name: str) -> str:
    if name.startswith("return_") and name.endswith("d"):
        return f"{name.removeprefix('return_').removesuffix('d')}-day return"
    if name.startswith("dist_sma_"):
        return f"distance to the {name.removeprefix('dist_sma_')}-day average"
    if name.startswith("vol_"):
        return f"{name.removeprefix('vol_')}-day realised volatility"
    if name.startswith("rsi_"):
        return f"RSI {name.removeprefix('rsi_')}"
    names = {
        "drop_vs_prev_close": "drop versus the previous close",
        "drop_vs_open": "drop versus the open",
        "drop_vs_vwap": "drop versus the volume-weighted average price",
        "macd_hist": "MACD histogram",
        "bollinger_pct_b": "Bollinger percent B",
        "atr_pct": "average true range as a fraction of price",
        "week52_pos": "position in the 52-week range",
        "volume_z": "volume z-score",
        "premium_to_inav": "premium to iNAV",
        "rs_vs_index": "relative strength versus the index",
        "vix_level": "India VIX level",
        "vix_change": "India VIX change",
        "day_of_year": "day of the year",
    }
    return names.get(name, name.replace("_", " "))
