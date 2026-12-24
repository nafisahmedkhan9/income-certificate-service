import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import APIRouter, FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.ai.groq import GroqProvider
from app.api import admin, ai, applications, auth, dashboard, documents, health
from app.config import Settings, get_settings
from app.database import Database
from app.middleware.body_limit import BodyLimitMiddleware
from app.middleware.origin import OriginCheckMiddleware
from app.security.throttle import LoginThrottle
from app.services import bootstrap
from app.services.documents import MAX_FILE_BYTES
from app.utils.errors import register_error_handlers

logging.basicConfig(level=logging.INFO)

DESCRIPTION = """
AI-assisted workflow for Maharashtra income certificate applications.

**Assignment prototype using synthetic data only.** It is not connected to Aaple Sarkar and must
not be used to issue certificates or decide eligibility. Log in with `POST /api/auth/login`; the
session cookie is then sent automatically.
"""


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()
    database = Database(settings.database_path)

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        bootstrap.initialize(database, settings)
        yield
        if app.state.ai_provider:
            app.state.ai_provider.close()
        database.dispose()

    app = FastAPI(
        title="SevaSetu AI", description=DESCRIPTION, version="0.1.0", lifespan=lifespan
    )
    app.state.settings = settings
    app.state.database = database
    app.state.login_throttle = LoginThrottle()
    app.state.ai_provider = GroqProvider.from_settings(settings)

    register_error_handlers(app)
    app.add_middleware(BodyLimitMiddleware, max_bytes=MAX_FILE_BYTES + 64 * 1024)
    app.add_middleware(OriginCheckMiddleware, allowed_origins=settings.origins)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT"],
        allow_headers=["Content-Type"],
    )

    api = APIRouter(prefix="/api")
    for module in (health, auth, dashboard, applications, documents, ai, admin):
        api.include_router(module.router)
    app.include_router(api)
    return app


app = create_app()
