from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import Depends, FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.bot.runner import start_bot_and_worker, stop_bot_and_worker
from app.config import Settings
from app.constants import ErrorCode
from app.db import create_engine_and_sessionmaker
from app.deps import get_current_user
from app.errors import AppError, app_error_handler
from app.logging import configure_logging
from app.models import User
from app.rate_limit import SlidingWindowRateLimiter
from app.routers import events as events_router
from app.routers import rooms as rooms_router
from app.routers import selection as selection_router
from app.routers import time_scheduling as time_scheduling_router
from app.schemas.rooms import MeResponse


def _find_frontend_dist() -> Path | None:
    resolved = Path(__file__).resolve()
    candidates = [
        resolved.parents[2] / "frontend" / "dist",
        resolved.parent / "static",
        resolved.parents[1] / "static",
    ]
    for candidate in candidates:
        if (candidate / "index.html").is_file():
            return candidate
    return None


def create_app(
    settings: Settings | None = None,
    start_background_tasks: bool = True,
) -> FastAPI:
    app_settings = settings or Settings()
    configure_logging(app_settings.env)
    engine, session_maker = create_engine_and_sessionmaker(app_settings.database_url)
    rate_limiter = SlidingWindowRateLimiter(max_requests=app_settings.rate_limit_per_minute)

    @asynccontextmanager
    async def lifespan(application: FastAPI) -> AsyncIterator[None]:
        runtime = None
        if application.state.start_background_tasks:
            runtime = await start_bot_and_worker(session_maker, app_settings)
        try:
            yield
        finally:
            await stop_bot_and_worker(runtime)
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
    app.include_router(time_scheduling_router.router)

    dist_dir = _find_frontend_dist()
    if dist_dir is not None:
        assets_dir = dist_dir / "assets"
        if assets_dir.is_dir():
            app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="assets")

        index_file = dist_dir / "index.html"

        @app.get("/{full_path:path}", include_in_schema=False)
        async def serve_spa(full_path: str) -> FileResponse:
            if full_path == "api" or full_path.startswith("api/"):
                raise AppError(404, ErrorCode.NOT_FOUND, "Endpoint not found.")
            requested = (dist_dir / full_path).resolve()
            if full_path and requested.is_file() and dist_dir.resolve() in requested.parents:
                return FileResponse(requested)
            return FileResponse(index_file)

    return app


app = create_app(start_background_tasks=True)
