"""Wire the process. Tests pass STORAGE=memory and a fake clock."""

from __future__ import annotations

from dataclasses import dataclass, field

from sqlalchemy import text

from app.adapters.broker.guarded import GuardedBroker
from app.adapters.broker.paper import PaperBroker
from app.adapters.broker.resilient import ResilientBroker
from app.adapters.broker.stubs import DhanBroker, GrowwBroker, KiteBroker
from app.adapters.data.fake import FakeMarketData
from app.adapters.data.nse_holidays import fetch_nse_holidays
from app.adapters.memory.repos import (
    MemoryAuditRepo,
    MemoryConfigRepo,
    MemoryJobRepo,
    MemoryLoginRepo,
    MemoryProviderRepo,
    MemorySecretRepo,
)
from app.adapters.notify.channels import DiscordNotifier, EmailNotifier, RoutingNotifier, TelegramNotifier
from app.application.audit import AuditService
from app.application.auth import AuthService
from app.application.calendar_service import CalendarService
from app.application.orders import BatchPlacer
from app.application.replay import ReplayHarness
from app.config.service import ConfigService
from app.core.cache import TTLCache
from app.core.clock import SystemClock
from app.core.inbound import WindowLimiter
from app.core.logging import configure_logging
from app.core.redaction import configure_redaction
from app.core.secrets import SecretStore
from app.core.settings import Settings, get_settings
from app.domain.ports import OrderRequest


@dataclass
class SchedulerStatus:
    running: bool = False
    leader: bool = False


@dataclass
class Container:
    settings: Settings
    clock: object
    config: ConfigService
    audit: AuditService
    jobs: object
    calendar: CalendarService
    auth: AuthService
    notifier: object
    broker: object
    providers: object
    secrets: SecretStore
    scheduler: SchedulerStatus
    batches: BatchPlacer
    write_limiter: WindowLimiter
    engine: object | None
    replay: ReplayHarness = field(default_factory=ReplayHarness)
    session_factory: object | None = None
    universe: object | None = None
    sip: object | None = None
    market: object | None = None
    ml: object | None = None
    jev: object | None = None
    backtest: object | None = None

    async def ping(self) -> bool:
        if self.engine is None:
            return True
        try:
            async with self.engine.connect() as connection:
                await connection.execute(text("SELECT 1"))
            return True
        except Exception:
            return False


def _repos(settings: Settings) -> tuple[object, object, object, object, object, object, object | None, object | None]:
    if settings.storage == "memory":
        return (
            MemoryConfigRepo(),
            MemoryAuditRepo(),
            MemoryJobRepo(),
            MemoryProviderRepo(),
            MemorySecretRepo(),
            MemoryLoginRepo(),
            None,
            None,
        )
    from app.adapters.db.repos import (
        PgAuditRepo,
        PgConfigRepo,
        PgJobRepo,
        PgLoginRepo,
        PgProviderRepo,
        PgSecretRepo,
    )
    from app.adapters.db.session import make_engine

    engine, factory = make_engine(settings.database_url)
    return (
        PgConfigRepo(factory),
        PgAuditRepo(factory),
        PgJobRepo(factory),
        PgProviderRepo(factory),
        PgSecretRepo(factory),
        PgLoginRepo(factory),
        engine,
        factory,
    )


def build_broker(active: str) -> object:
    if active == "paper":
        return PaperBroker()
    if active == "dhan":
        return DhanBroker()
    if active == "kite":
        return KiteBroker()
    if active == "groww":
        return GrowwBroker()
    raise ValueError(active)


def _backtest_repo(settings: Settings, factory):
    if settings.storage == "memory" or factory is None:
        from app.adapters.memory.backtest import MemoryBacktestRepo

        return MemoryBacktestRepo()
    from app.adapters.db.backtest_repo import PgBacktestRepo

    return PgBacktestRepo(factory)


def build_container(
    settings: Settings | None = None,
    clock: object | None = None,
    hasher: object | None = None,
    holiday_fetcher: object | None = None,
) -> Container:
    settings = settings or get_settings()
    clock = clock or SystemClock()
    configure_logging()
    configure_redaction(
        ["password", "secret", "token", "api_key", "authorization"],
        [
            settings.admin_password,
            settings.viewer_password,
            settings.api_key,
            settings.telegram_bot_token,
            settings.discord_webhook_url,
            settings.smtp_password,
            settings.app_secret_key,
            settings.typesafe_api_key,
        ],
    )
    config_repo, audit_repo, job_repo, provider_repo, secret_repo, login_repo, engine, factory = _repos(settings)
    config_cache = TTLCache(ttl_sec=10, clock=clock)
    config = ConfigService(settings.config_dir, config_repo, clock, config_cache)
    audit = AuditService(audit_repo, clock)
    if settings.storage == "memory":
        from app.adapters.memory.calendar import MemoryCalendarRepo

        calendar_repo = MemoryCalendarRepo()
    else:
        from app.adapters.db.calendar_repo import PgCalendarRepo

        calendar_repo = PgCalendarRepo(factory)
    calendar = CalendarService(
        config,
        calendar_repo,
        holiday_fetcher or fetch_nse_holidays,
        TTLCache(ttl_sec=3600, clock=clock),
        clock,
    )
    inner = ResilientBroker(build_broker("paper"), clock, provider_repo=provider_repo)
    broker = GuardedBroker(inner, config, clock)
    telegram = TelegramNotifier(settings.telegram_bot_token, settings.telegram_chat_id, timeout_sec=8)
    discord = DiscordNotifier(settings.discord_webhook_url, timeout_sec=8)
    email = EmailNotifier(
        settings.smtp_host,
        settings.smtp_port,
        settings.smtp_username,
        settings.smtp_password,
        settings.smtp_from,
        settings.smtp_to,
        timeout_sec=8,
    )
    notifier = RoutingNotifier(config, clock, telegram, email, discord)

    async def place(order: OrderRequest):
        return await broker.place_order(order)

    async def record(event: dict) -> None:
        await audit.write(
            actor="system",
            event_type="order.batch",
            entity_type="order_batch",
            entity_id="shutdown",
            payload=event,
            config_version=None,
        )

    if settings.storage == "memory":
        from app.adapters.memory.etf import MemoryEtfRepo

        universe = MemoryEtfRepo(created_at=clock.now_utc())
    else:
        from app.adapters.db.etf_repo import PgEtfRepo

        universe = PgEtfRepo(factory)
    if settings.storage == "memory":
        from app.adapters.memory.sip import MemorySipRepo

        sip = MemorySipRepo()
    else:
        from app.adapters.db.sip_repo import PgSipRepo

        sip = PgSipRepo(factory)
    from app.adapters.memory.ml import MemoryMlRepo
    from app.adapters.ml.jev import JevService

    ml = MemoryMlRepo()
    jev = JevService(
        api_key=settings.typesafe_api_key,
        config=config,
        repo=ml,
        clock=clock,
        notifier=notifier,
    )
    container = Container(
        settings=settings,
        clock=clock,
        config=config,
        audit=audit,
        jobs=job_repo,
        calendar=calendar,
        auth=AuthService(settings, config, clock, login_repo, hasher=hasher),
        notifier=notifier,
        broker=broker,
        providers=provider_repo,
        secrets=SecretStore(secret_repo, settings.app_secret_key),
        scheduler=SchedulerStatus(),
        batches=BatchPlacer(place, record),
        write_limiter=WindowLimiter(clock),
        engine=engine,
        session_factory=factory,
        universe=universe,
        sip=sip,
        market=FakeMarketData({}),
        ml=ml,
        jev=jev,
        backtest=_backtest_repo(settings, factory),
    )
    from app.application.sip.replay import register_replay

    register_replay(container.replay)
    return container
