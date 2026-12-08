from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from fastapi import Depends, FastAPI

from app.config import Settings
from app.db import create_engine_and_sessionmaker
from app.deps import get_current_user
from app.errors import AppError, app_error_handler
from app.logging import configure_logging
from app.models import User
from app.rate_limit import SlidingWindowRateLimiter
from app.routers import events as events_router
from app.routers import rooms as rooms_router
from app.routers import selection as selection_router
from app.schemas.rooms import MeResponse


def create_app(
    settings: Settings | None = None,
    start_background_tasks: bool = True,
) -> FastAPI:
    app_settings = settings or Settings()
    configure_logging(app_settings.env)
    engine, session_maker = create_engine_and_sessionmaker(app_settings.database_url)
    rate_limiter = SlidingWindowRateLimiter(max_requests=app_settings.rate_limit_per_minute)

    @asynccontextmanager
    async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
        try:
            yield
        finally:
            await engine.dispose()

    app = FastAPI(
        title="Choice Book Club API",
        version="0.1.0",
        lifespan=lifespan,
    )
    app.state.settings = app_settings
    app.state.engine = engine
    app.state.session_maker = session_maker
    app.state.rate_limiter = rate_limiter
    app.state.start_background_tasks = start_background_tasks

    app.add_exception_handler(AppError, app_error_handler)

    @app.get("/api/health", tags=["system"])
    async def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.get("/api/me", response_model=MeResponse, tags=["system"])
    async def me(current_user: User = Depends(get_current_user)) -> MeResponse:
        return MeResponse(
            id=current_user.id,
            telegram_id=current_user.telegram_id,
            username=current_user.username,
            first_name=current_user.first_name,
            last_name=current_user.last_name,
        )

    app.include_router(rooms_router.router)
    app.include_router(events_router.router)
    app.include_router(selection_router.router)
    return app


app = create_app(start_background_tasks=True)
