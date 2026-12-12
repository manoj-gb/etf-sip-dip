"""Cross-field rules. Failures name the field the user must fix."""

from __future__ import annotations

from app.config.models import AppConfig


class ConfigRejected(Exception):
    def __init__(self, errors: list[dict[str, str]]) -> None:
        self.errors = errors
        super().__init__(errors)


def _err(path: str, message: str) -> dict[str, str]:
    return {"path": path, "message": message}


def validate_config(cfg: AppConfig) -> None:
    errors: list[dict[str, str]] = []
    schedule = cfg.schedule
    if not (
        schedule.decision_window_start
        < schedule.decision_window_end
        <= schedule.order_cutoff
        <= cfg.market.close
    ):
        errors.append(
            _err(
                "schedule.decision_window_start",
                "decision_window_start must be earlier than decision_window_end, "
                "which must be at or before order_cutoff, which must be at or before market.close",
            )
        )
    if cfg.basket.etfs:
        total = sum(leg.target_weight for leg in cfg.basket.etfs)
        if abs(total - 1.0) > 1e-6:
            errors.append(_err("basket.etfs", "target weights must sum to 1"))
        for index, leg in enumerate(cfg.basket.etfs):
            if not leg.min_weight <= leg.target_weight <= leg.max_weight:
                errors.append(
                    _err(
                        f"basket.etfs.{index}.target_weight",
                        "target weight must sit between min_weight and max_weight",
                    )
                )
    if cfg.sip.quota_mode != "equal_per_trading_day":
        errors.append(
            _err(
                "sip.quota_mode",
                "only equal_per_trading_day is available; front_loaded and custom_weights are not implemented",
            )
        )
    if cfg.risk.mode == "live" and cfg.broker.active == "paper":
        errors.append(_err("risk.mode", "live mode cannot use the paper broker"))
    if cfg.risk.mode == "live" and not checklist_green(cfg):
        errors.append(_err("risk.mode", "live checklist is not green"))
    if errors:
        raise ConfigRejected(errors)


def checklist_green(cfg: AppConfig) -> bool:
    return (
        cfg.risk.static_ip_registered
        and cfg.risk.kill_switch_tested
        and cfg.risk.paper_days_completed >= cfg.risk.live_min_paper_days
    )


def checklist_view(cfg: AppConfig) -> dict[str, bool]:
    paper_days = cfg.risk.paper_days_completed >= cfg.risk.live_min_paper_days
    items = {
        "static_ip_registered": cfg.risk.static_ip_registered,
        "paper_days": paper_days,
        "kill_switch_tested": cfg.risk.kill_switch_tested,
    }
    items["all_green"] = all(items.values())
    return items
