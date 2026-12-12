"""JSON-safe copies of a decision so a replay can run the same inputs again."""

from __future__ import annotations

from decimal import Decimal

from app.domain.sip.evaluate_day import evaluate_day
from app.domain.sip.state import DayInput, DayResult, Leg, Reason, Rules, Tier, Vote


def _dec(value: Decimal) -> str:
    return format(value, "f")


def _parse_dec(value: object) -> Decimal:
    return Decimal(str(value))


def dump_input(inp: DayInput) -> dict:
    rules = inp.rules
    return {
        "legs": [
            {
                "symbol": leg.symbol,
                "target_weight": _dec(leg.target_weight),
                "min_weight": _dec(leg.min_weight),
                "max_weight": _dec(leg.max_weight),
                "ltp_paise": leg.ltp_paise,
                "quote_age_sec": leg.quote_age_sec,
                "reference_paise": leg.reference_paise,
                "premium_pct": None if leg.premium_pct is None else _dec(leg.premium_pct),
                "holding_paise": leg.holding_paise,
                "tradable": leg.tradable,
            }
            for leg in inp.legs
        ],
        "carry": [[key, amount] for key, amount in inp.carry],
        "budget_paise": inp.budget_paise,
        "deployed_paise": inp.deployed_paise,
        "accrued_paise": inp.accrued_paise,
        "remaining_days": inp.remaining_days,
        "votes": [
            {"model": vote.model, "mode": vote.mode, "probability": _dec(vote.probability)} for vote in inp.votes
        ],
        "force": inp.force,
        "manual_skip": inp.manual_skip,
        "rules": {
            "min_drop_pct": _dec(rules.min_drop_pct),
            "scope": rules.scope,
            "max_premium_pct": _dec(rules.max_premium_pct),
            "tiers": [
                {"drop": _dec(tier.drop), "deploy": _dec(tier.deploy), "pull_forward": _dec(tier.pull_forward)}
                for tier in rules.tiers
            ],
            "max_deploy_paise": rules.max_deploy_paise,
            "max_carry_paise": rules.max_carry_paise,
            "force_last_n": rules.force_last_n,
            "min_order_paise": rules.min_order_paise,
            "fresh_sec": rules.fresh_sec,
            "min_quotes": rules.min_quotes,
            "limit_offset_bps": rules.limit_offset_bps,
            "tilt": _dec(rules.tilt),
            "tolerance": _dec(rules.tolerance),
            "rollover": rules.rollover,
            "index_drop_pct": None if rules.index_drop_pct is None else _dec(rules.index_drop_pct),
            "gate_min_prob": _dec(rules.gate_min_prob),
            "gate_vote_rule": rules.gate_vote_rule,
        },
    }


def load_input(payload: dict) -> DayInput:
    rules = payload["rules"]
    return DayInput(
        legs=tuple(
            Leg(
                item["symbol"],
                _parse_dec(item["target_weight"]),
                _parse_dec(item["min_weight"]),
                _parse_dec(item["max_weight"]),
                item["ltp_paise"],
                item["quote_age_sec"],
                item["reference_paise"],
                None if item["premium_pct"] is None else _parse_dec(item["premium_pct"]),
                item["holding_paise"],
                item["tradable"],
            )
            for item in payload["legs"]
        ),
        carry=tuple((key, amount) for key, amount in payload["carry"]),
        budget_paise=payload["budget_paise"],
        deployed_paise=payload["deployed_paise"],
        accrued_paise=payload["accrued_paise"],
        remaining_days=payload["remaining_days"],
        rules=Rules(
            _parse_dec(rules["min_drop_pct"]),
            rules["scope"],
            _parse_dec(rules["max_premium_pct"]),
            tuple(
                Tier(_parse_dec(tier["drop"]), _parse_dec(tier["deploy"]), _parse_dec(tier["pull_forward"]))
                for tier in rules["tiers"]
            ),
            rules["max_deploy_paise"],
            rules["max_carry_paise"],
            rules["force_last_n"],
            rules["min_order_paise"],
            rules["fresh_sec"],
            rules["min_quotes"],
            rules["limit_offset_bps"],
            _parse_dec(rules["tilt"]),
            _parse_dec(rules["tolerance"]),
            rules["rollover"],
            None if rules["index_drop_pct"] is None else _parse_dec(rules["index_drop_pct"]),
            _parse_dec(rules["gate_min_prob"]),
            rules["gate_vote_rule"],
        ),
        votes=tuple(
            Vote(item["model"], item["mode"], _parse_dec(item["probability"])) for item in payload.get("votes", [])
        ),
        force=payload.get("force", False),
        manual_skip=payload.get("manual_skip", False),
    )


def dump_result(result: DayResult) -> dict:
    return {
        "verdict": result.verdict,
        "reasons": [{"code": reason.code, "message": reason.message, "etf": reason.etf} for reason in result.reasons],
        "per_etf": [
            {
                "symbol": leg.symbol,
                "ltp_paise": leg.ltp_paise,
                "reference_paise": leg.reference_paise,
                "drop_pct": None if leg.drop_pct is None else _dec(leg.drop_pct),
                "premium_pct": None if leg.premium_pct is None else _dec(leg.premium_pct),
                "amount_paise": leg.amount_paise,
                "units": leg.units,
                "limit_price_paise": leg.limit_price_paise,
            }
            for leg in result.per_etf
        ],
        "orders": [
            {
                "symbol": order.symbol,
                "qty": order.qty,
                "limit_price_paise": order.limit_price_paise,
                "spend_paise": order.spend_paise,
                "from_carry_paise": order.from_carry_paise,
                "pull_paise": order.pull_paise,
            }
            for order in result.orders
        ],
        "carry_before": [[key, amount] for key, amount in result.carry_before],
        "carry_after": [[key, amount] for key, amount in result.carry_after],
        "quota_paise": result.quota_paise,
        "pull_paise": result.pull_paise,
        "spent_paise": result.spent_paise,
        "accrued_paise": result.accrued_paise,
    }


def replay_value(snapshot: dict) -> dict:
    return dump_result(evaluate_day(load_input(snapshot)))


def reason_payload(reasons: tuple[Reason, ...]) -> list[dict]:
    return [{"code": reason.code, "message": reason.message, "etf": reason.etf} for reason in reasons]
