"""API process."""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.http import include_routes
from app.application.container import build_container
from app.config.models import AppConfig
from app.core.redaction import configure_redaction


@asynccontextmanager
async def _lifespan(app: FastAPI):
    container = app.state.container
    cfg = await container.config.effective()
    configure_redaction(
        cfg.logging.secret_patterns,
        [
            container.settings.admin_password,
            container.settings.viewer_password,
            container.settings.api_key,
            container.settings.telegram_bot_token,
            container.settings.discord_webhook_url,
            container.settings.smtp_password,
        ],
    )
    yield
    await container.batches.shutdown()


def create_app(container=None) -> FastAPI:
    if container is None:
        container = build_container()
    app = FastAPI(title="INSIDER Foundation API", version="0.1.0", lifespan=_lifespan)
    app.state.container = container
    base = AppConfig.model_validate(container.config.base_layer())
    app.add_middleware(
        CORSMiddleware,
        allow_origins=base.auth.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    include_routes(app)
    return app


app = create_app()
