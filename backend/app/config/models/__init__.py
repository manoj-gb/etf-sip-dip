"""Pydantic group models. Code defaults are the first config layer."""

from __future__ import annotations

from datetime import date, time
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class _Group(BaseModel):
    model_config = ConfigDict(extra="forbid")


class SpecialSession(_Group):
    date: date
    open: time
    close: time


class MarketConfig(_Group):
    timezone: str = "Asia/Kolkata"
    open: time = time(9, 15)
    close: time = time(15, 30)
    holiday_url: str = "https://www.nseindia.com/api/holiday-master?type=trading"
    holiday_referer: str = "https://www.nseindia.com/resource-center/exchange-communication-holidays"
    holiday_user_agent: str = (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"
    )
    holiday_segment: str = "CM"
    holiday_retry_sec: int = Field(default=300, ge=1)
    holiday_overrides: list[date] = Field(default_factory=list)
    special_sessions: list[SpecialSession] = Field(default_factory=list)


class SipConfig(_Group):
    monthly_budget_inr: int = Field(default=30000, ge=0)
    plan_start: date | None = None
    plan_end: date | None = None
    quota_mode: Literal["equal_per_trading_day", "front_loaded", "custom_weights"] = "equal_per_trading_day"
    quota_custom_weights: list[float] = Field(default_factory=list)
    rollover_unspent_month_end: bool = False


class EtfLeg(_Group):
    symbol: str
    target_weight: float
    min_weight: float = 0.1
    max_weight: float = 0.6


class BasketConfig(_Group):
    etfs: list[EtfLeg] = Field(default_factory=list)
    default_min_weight: float = 0.1
    default_max_weight: float = 0.6
    rebalance_tilt: float = 0.5
    tolerance_band: float = 0.05


class ScheduleConfig(_Group):
    calendar_sync: time = time(6, 0)
    token_refresh: time = time(8, 30)
    pre_check: time = time(14, 45)
    decision_window_start: time = time(15, 0)
    decision_window_end: time = time(15, 15)
    order_cutoff: time = time(15, 20)
    reconcile: time = time(15, 45)
    eod_data: time = time(18, 30)
    outcome_labelling: time = time(19, 0)
    retrain: str = "sun 10:00"
    metrics_refresh: time = time(19, 30)
    retry_interval_min: int = Field(default=2, ge=1)
    max_retries: int = Field(default=3, ge=1)
    missed_window: Literal["skip", "run_late_until"] = "skip"
    run_late_until: time = time(16, 0)
    config_poll_sec: int = Field(default=10, ge=1)
    calendar_jobs: list[str] = Field(
        default_factory=lambda: [
            "token_refresh",
            "pre_check",
            "decision_window",
            "order_cutoff",
            "reconcile",
            "eod_data",
            "outcome_labelling",
            "metrics_refresh",
        ]
    )


class GradedTier(_Group):
    drop: float
    deploy: float
    pull_forward: float = 0.0


class DipRulesConfig(_Group):
    reference_price: Literal["prev_close", "open", "vwap", "sma_n"] = "prev_close"
    sma_n: int = Field(default=5, ge=1)
    min_drop_pct: float = 0.0
    scope: Literal["per_etf", "index_proxy", "basket_avg"] = "per_etf"
    max_premium_to_inav_pct: float = 0.5
    graded_tiers: list[GradedTier] = Field(default_factory=list)
    max_deploy_per_day_inr: int | None = None
    max_carry_inr: int | None = None
    force_deploy_last_n_days: int = 2
    min_order_value_inr: int = 500
    require_fresh_quote_sec: int = Field(default=120, ge=1)
    min_quotes: int = Field(default=1, ge=1)


class ExecutionConfig(_Group):
    order_type: Literal["limit", "market"] = "limit"
    limit_offset_bps: int = 10
    product: str = "CNC"
    cancel_unfilled_at_cutoff: bool = True
    reprice_attempts: int = 2
    whole_units_only: bool = True


class FeatureWindows(_Group):
    feature_set_version: str = "v1"
    return_days: list[int] = Field(default_factory=lambda: [1, 3, 5, 10, 20])
    rsi_period: int = Field(default=14, ge=1)
    macd_fast: int = Field(default=12, ge=1)
    macd_slow: int = Field(default=26, ge=1)
    macd_signal: int = Field(default=9, ge=1)
    bollinger_period: int = Field(default=20, ge=1)
    bollinger_std: float = 2.0
    atr_period: int = Field(default=14, ge=1)
    sma_windows: list[int] = Field(default_factory=lambda: [10, 50, 200])
    week52_days: int = Field(default=252, ge=2)
    vol_windows: list[int] = Field(default_factory=lambda: [10, 20])
    volume_z_window: int = Field(default=20, ge=2)
    relative_strength_days: int = Field(default=20, ge=1)


class MlConfig(_Group):
    enabled_models: list[str] = Field(default_factory=list)
    mode_per_model: dict[str, Literal["off", "shadow", "gating"]] = Field(default_factory=dict)
    horizon_days: int = 5
    label_threshold_pct: float = 0.0
    label_multiclass: bool = False
    gate_min_prob: float = 0.45
    gate_vote_rule: Literal["any", "majority", "all"] = "majority"
    promotion_min_days: int = 60
    promotion_min_samples: int = 100
    promotion_metric: str = "f1"
    promotion_max_calibration_gap: float = Field(default=0.1, ge=0, le=1)
    explain_top_n: int = Field(default=8, ge=1)
    explain_method: Literal["auto", "permutation"] = "auto"
    psi_bins: int = Field(default=10, ge=2)
    psi_alert: float = Field(default=0.25, ge=0)
    psi_recent_days: int = Field(default=30, ge=1)
    psi_reference_days: int = Field(default=90, ge=1)
    jev_model: str = "jev-1.13.0"
    jev_daily_call_budget: int = Field(default=50, ge=0)
    jev_min_confidence: float = Field(default=0.2, ge=0, le=1)
    jev_base_url: str = "https://api.typesafe.ai"
    jev_inr_per_million_input_tokens: float = Field(default=0, ge=0)
    train_lookback_years: int = 8
    calibration_bins: int = Field(default=10, ge=1)
    bootstrap_samples: int = Field(default=1000, ge=0)
    bootstrap_seed: int = 42
    min_history_days: int = Field(default=200, ge=1)
    test_days: int = Field(default=60, ge=1)
    embargo_days: int = Field(default=5, ge=0)
    min_train_days: int = Field(default=252, ge=1)
    calibration_days: int = Field(default=20, ge=0)
    probability_threshold: float = Field(default=0.5, ge=0, le=1)
    logreg_c: float = Field(default=1.0, gt=0)
    learning_rate: float = Field(default=0.1, gt=0)
    n_estimators: int = Field(default=50, ge=1)
    max_depth: int = Field(default=3, ge=1)
    depth_grid: list[int] = Field(default_factory=lambda: [3])
    ensemble_weights: dict[str, float] = Field(
        default_factory=lambda: {"logreg": 0.25, "hgb": 0.25, "xgb": 0.25, "lgbm": 0.25}
    )
    artifact_dir: str = "data/models"
    features: FeatureWindows = Field(default_factory=FeatureWindows)


class BrokerConfig(_Group):
    active: Literal["paper", "dhan", "kite", "groww"] = "paper"
    cost_schedule: str = "dhan"
    dhan_base_url: str = "https://api.dhan.co/v2"


class PaperConfig(_Group):
    slippage_bps: int = Field(default=5, ge=0)
    partial_fill_prob: float = Field(default=0, ge=0, le=1)
    seed: int = 1


class DataConfig(_Group):
    quote_providers: list[str] = Field(default_factory=lambda: ["angel", "fyers", "upstox", "nse_eod"])
    rate_limit_per_sec: float = 1
    india_vix_file: str = ""
    fii_dii_file: str = ""


class ScreenerConfig(_Group):
    benchmark_index: str = "Nifty 50"
    risk_free_rate: str = "0.065"
    trading_days_per_year: int = Field(default=252, ge=1)
    liquidity_floor_inr: int = Field(default=10_000_000, ge=0)
    stale_after_hours: int = Field(default=36, ge=1)
    compare_limit: int = Field(default=4, ge=1)
    data_dir: str = ""
    dip_frequency_method: Literal["close_vs_prev_close", "intraday_vs_prev_close"] = "close_vs_prev_close"
    cap_benchmark_terms: list[str] = Field(default_factory=lambda: ["Smallcap", "Midcap"])


class RiskConfig(_Group):
    mode: Literal["paper", "live"] = "paper"
    kill_switch: bool = False
    max_orders_per_day: int = Field(default=6, ge=0)
    max_inr_per_day: int = Field(default=100000, ge=0)
    max_single_order_inr: int = Field(default=50000, ge=0)
    live_min_paper_days: int = 30
    paper_days_completed: int = 0
    static_ip_registered: bool = False
    kill_switch_tested: bool = False
    live_confirmation_phrase: str = "ENABLE LIVE"


class QuietHours(_Group):
    start: time
    end: time


class NotificationsConfig(_Group):
    channels: list[Literal["telegram", "email", "discord"]] = Field(default_factory=lambda: ["telegram"])
    events: list[str] = Field(default_factory=list)
    quiet_hours: QuietHours | None = None


class StrategyLabConfig(_Group):
    unlock_holdings_inr: int = 300000
    collateral_use_fraction: float = 0.5
    daily_stop_pct: float = 1.0
    daily_target_pct: float = 3.0
    weekly_dd_halt_pct: float = 3
    monthly_dd_halt_pct: float = 6
    max_trades_per_day: int = 3
    no_new_entries_after: time = time(14, 45)
    square_off_time: time = time(15, 15)
    event_blackout_dates: list[date] = Field(default_factory=list)


class TimeoutConfig(_Group):
    default: float = 8


class RetryConfig(_Group):
    max_attempts: int = Field(default=3, ge=1)
    backoff_base_ms: int = 500
    backoff_max_ms: int = 8000


class BreakerConfig(_Group):
    failure_threshold: int = Field(default=5, ge=1)
    window_sec: int = 120
    cooldown_sec: int = 60
    probe_calls: int = Field(default=1, ge=1)


class ResilienceConfig(_Group):
    timeout_sec: TimeoutConfig = Field(default_factory=TimeoutConfig)
    retry: RetryConfig = Field(default_factory=RetryConfig)
    breaker: BreakerConfig = Field(default_factory=BreakerConfig)
    on_stale_data: Literal["skip_and_alert"] = "skip_and_alert"


class ProviderLimit(_Group):
    per_sec: float = 1
    burst: int = 1


class ApiLimit(_Group):
    login_per_min: int = 5
    write_per_min: int = 60


class LockoutConfig(_Group):
    minutes: int = 15
    failures: int = 5


class RateLimitConfig(_Group):
    providers: dict[str, ProviderLimit] = Field(default_factory=dict)
    api: ApiLimit = Field(default_factory=ApiLimit)
    lockout: LockoutConfig = Field(default_factory=LockoutConfig)


class CacheConfig(_Group):
    ttl_config_sec: int = 10
    ttl_calendar_sec: int = 3600
    ttl_metrics_sec: int = 300


class AuthConfig(_Group):
    session_idle_min: int = 30
    session_absolute_hours: int = 12
    totp_enabled: bool = False
    viewer_enabled: bool = False
    password_hash: Literal["argon2id"] = "argon2id"
    cookie_secure: bool = False
    cors_origins: list[str] = Field(default_factory=lambda: ["http://localhost:5173"])


class LoggingConfig(_Group):
    secret_patterns: list[str] = Field(
        default_factory=lambda: ["password", "secret", "token", "api_key", "authorization"]
    )


class BacktestTaxConfig(_Group):
    stcg_rate: float = 0.20
    ltcg_rate: float = 0.125
    ltcg_exemption_inr: int = 125000
    ltcg_holding_months: int = Field(default=12, ge=0)
    cess_rate: float = 0.04


class BacktestConfig(_Group):
    decision_price_proxy: Literal["close_of_day", "open_close_blend", "intraday"] = "close_of_day"
    open_close_blend: float = Field(default=0.5, ge=0, le=1)
    degradation_warn_pp: float = Field(default=1.0, ge=0)
    bootstrap_block_days: int = Field(default=20, ge=1)
    bootstrap_samples: int = Field(default=1000, ge=1)
    bootstrap_seed: int = 42
    projection_cagr_scenarios: list[float] = Field(default_factory=lambda: [0.12, 0.18, 0.25, 0.40])
    rolling_window_years: int = Field(default=10, ge=1)
    attribution_reference: str = "nifty50"
    index_proxy_enabled: bool = False
    fixed_sip_day: int = Field(default=1, ge=1, le=28)
    tax: BacktestTaxConfig = Field(default_factory=BacktestTaxConfig)


class UiConfig(_Group):
    palette_search_debounce_ms: int = Field(default=200, ge=0, le=2000)
    motion_fast_ms: int = Field(default=150, ge=0, le=1000)
    motion_base_ms: int = Field(default=220, ge=0, le=2000)
    motion_slow_ms: int = Field(default=340, ge=0, le=3000)
    hold_confirm_ms: int = Field(default=900, ge=200, le=5000)
    recent_etf_limit: int = Field(default=6, ge=1, le=20)


class WorkerConfig(_Group):
    leader_lock_key: int = 1001


class AppConfig(_Group):
    market: MarketConfig = Field(default_factory=MarketConfig)
    sip: SipConfig = Field(default_factory=SipConfig)
    basket: BasketConfig = Field(default_factory=BasketConfig)
    schedule: ScheduleConfig = Field(default_factory=ScheduleConfig)
    dip_rules: DipRulesConfig = Field(default_factory=DipRulesConfig)
    execution: ExecutionConfig = Field(default_factory=ExecutionConfig)
    ml: MlConfig = Field(default_factory=MlConfig)
    broker: BrokerConfig = Field(default_factory=BrokerConfig)
    paper: PaperConfig = Field(default_factory=PaperConfig)
    data: DataConfig = Field(default_factory=DataConfig)
    screener: ScreenerConfig = Field(default_factory=ScreenerConfig)
    risk: RiskConfig = Field(default_factory=RiskConfig)
    notifications: NotificationsConfig = Field(default_factory=NotificationsConfig)
    strategy_lab: StrategyLabConfig = Field(default_factory=StrategyLabConfig)
    backtest: BacktestConfig = Field(default_factory=BacktestConfig)
    resilience: ResilienceConfig = Field(default_factory=ResilienceConfig)
    ratelimit: RateLimitConfig = Field(default_factory=RateLimitConfig)
    cache: CacheConfig = Field(default_factory=CacheConfig)
    auth: AuthConfig = Field(default_factory=AuthConfig)
    logging: LoggingConfig = Field(default_factory=LoggingConfig)
    ui: UiConfig = Field(default_factory=UiConfig)
    worker: WorkerConfig = Field(default_factory=WorkerConfig)
